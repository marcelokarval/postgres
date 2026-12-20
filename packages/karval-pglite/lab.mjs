import { PGlite } from '@electric-sql/pglite';
import { loadAssets, validatePackage, wrapExtensions, createWithPreload } from './assets.mjs';
import { PGLiteSocketServer } from '@electric-sql/pglite-socket';
import { pgcrypto } from '@electric-sql/pglite/contrib/pgcrypto';
import { vector } from '@electric-sql/pglite-pgvector';
import { createHash, randomUUID } from 'node:crypto';
import * as fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const sha = data => createHash('sha256').update(data).digest('hex');
const [command, workspaceArg, task, profile = 'core', snapshotArg] = process.argv.slice(2);
if (!['init', 'serve', 'teardown', 'snapshot'].includes(command) || !workspaceArg || !/^[a-zA-Z0-9][a-zA-Z0-9_-]{0,39}$/.test(task || '')) throw Error('Uso: node lab.mjs init|serve|teardown WORKSPACE TAREFA [core|vector]');
if (!['core', 'vector'].includes(profile)) throw Error('Perfil desconhecido');
let manifest, packageInfo, seed, assetIdentity;
if (command !== 'teardown') {
  manifest = JSON.parse(await fs.readFile(path.join(here, 'manifest.json')));
  packageInfo = await validatePackage(manifest, here);
  ({seed, identity:assetIdentity} = await loadAssets(manifest, here));
}
const workspace = await fs.realpath(workspaceArg);
const root = path.join(workspace, '.karval-pglite');
const dir = path.join(root, task);
const markerPath = path.join(dir, 'owner.json');
async function checkDir(p) {
  const st = await fs.lstat(p);
  if (!st.isDirectory() || st.isSymbolicLink() || await fs.realpath(p) !== p) throw Error(`Diretório inválido: ${p}`);
}
async function owned() {
  await checkDir(root); await checkDir(dir);
  const st = await fs.lstat(markerPath);
  if (!st.isFile() || st.isSymbolicLink()) throw Error('Marcador inválido');
  const m = JSON.parse(await fs.readFile(markerPath));
  if (m.workspace !== workspace || m.task !== task || m.format !== 1 || !m.owner || !['initializing', 'ready'].includes(m.state)) throw Error('Marcador de posse inválido');
  return m;
}
async function locked(action) {
  const lock = path.join(dir, 'active');
  await fs.mkdir(lock); // atomic: an active process owns this resource
  try { return await action(); } finally { await fs.rmdir(lock); }
}
const identity = command === 'teardown' ? undefined : sha(JSON.stringify({ manifest, profile }));
// Hash file names, lengths and contents in stable order; reject links and special files.
async function treeHash(dir) {
  const hash = createHash('sha256');
  async function walk(base, relative = '') {
    for (const name of (await fs.readdir(base)).sort()) {
      const rel = path.join(relative, name), file = path.join(base, name);
      const st = await fs.lstat(file);
      if (st.isDirectory()) { hash.update(`D${JSON.stringify(rel)}\n`); await walk(file, rel); }
      else if (st.isFile()) { const content = await fs.readFile(file); hash.update(`F${JSON.stringify(rel)}:${content.length}\n`); hash.update(content); }
      else throw Error('Snapshot contém arquivo inválido');
    }
  }
  await walk(dir); return hash.digest('hex');
}

if (command === 'init') {
  await fs.mkdir(root, { mode: 0o700, recursive: true }); await checkDir(root);
  await fs.mkdir(dir, { mode: 0o700 });
  try {
    await locked(async () => {
      const owner = {format:1, workspace, task, owner: randomUUID(), profile, identity, state:'initializing'};
      const initialPath = path.join(dir, 'owner.initializing.tmp');
      await fs.writeFile(initialPath, JSON.stringify(owner)+'\n', {flag:'wx', mode:0o600});
      await fs.rename(initialPath, markerPath);
      let restored = false;
      if (snapshotArg) {
        try {
          const snapshot = path.resolve(snapshotArg);
          await checkDir(snapshot);
          await checkDir(path.join(snapshot, 'data'));
          const metadata = JSON.parse(await fs.readFile(path.join(snapshot, 'snapshot.json')));
          if (metadata.format !== 1 || metadata.identity !== identity || metadata.hash !== await treeHash(path.join(snapshot, 'data'))) throw Error('Snapshot incompatível');
          await fs.cp(path.join(snapshot, 'data'), path.join(dir, 'data'), {recursive:true, errorOnExist:true});
          restored = true;
        } catch (err) {
          await fs.rm(path.join(dir, 'data'), {recursive:true, force:true});
          console.error(`Snapshot descartado; reconstruindo seed: ${err.message}`);
        }
      }
      let version;
      const preload = wrapExtensions(profile === 'vector' ? {pgcrypto, vector} : {pgcrypto});
      const db = await createWithPreload(PGlite.create.bind(PGlite), path.join(dir, 'data'), preload);
      let preloadInfo;
      try {
        preloadInfo = await preload.verify(db);
        await db.exec('CREATE EXTENSION IF NOT EXISTS pgcrypto;');
        if (profile === 'vector') await db.exec('CREATE EXTENSION IF NOT EXISTS vector;');
        if (!restored) await db.exec(seed.toString());
        version = (await db.query('select version()')).rows[0].version;
      } finally { await db.close(); }
      owner.state = 'ready';
      const readyPath = path.join(dir, 'owner.ready.tmp');
      await fs.writeFile(readyPath, JSON.stringify(owner)+'\n', {flag:'wx', mode:0o600});
      await fs.rename(readyPath, markerPath);
      console.log(JSON.stringify({task, profile, identity, seed: manifest.seed.sha256, version, source: restored ? 'snapshot' : 'seed', level:'T1', asset:{...assetIdentity,result:restored ? 'restored' : 'applied'}, package:packageInfo, preload:preloadInfo}));
    });
  } catch (err) { console.error('Inicialização incompleta: remova com teardown após verificar o marcador.'); throw err; }
} else if (command === 'snapshot') {
  if (!snapshotArg) throw Error('Informe o diretório novo do snapshot após o perfil');
  await owned();
  await locked(async () => {
    const owner = await owned();
    if (owner.state !== 'ready' || owner.identity !== identity || owner.profile !== profile) throw Error('Laboratório incompatível');
    const destination = path.resolve(snapshotArg);
    if (destination === root || destination.startsWith(root + path.sep)) throw Error('Snapshot deve ficar fora dos laboratórios');
    await fs.mkdir(destination, {mode:0o700});
    try {
      await fs.cp(path.join(dir, 'data'), path.join(destination, 'data'), {recursive:true, errorOnExist:true});
      const hash = await treeHash(path.join(destination, 'data'));
      await fs.writeFile(path.join(destination, 'snapshot.json'), JSON.stringify({format:1, identity, hash})+'\n', {flag:'wx', mode:0o600});
      console.log(JSON.stringify({identity, hash, level:'T1'}));
    } catch (err) { await fs.rm(destination, {recursive:true, force:true}); throw err; }
  });
} else if (command === 'teardown') {
  await owned();
  const lock = path.join(dir, 'active');
  await fs.mkdir(lock);
  try { await owned(); await fs.rm(dir, {recursive:true}); } catch (err) { await fs.rmdir(lock).catch(() => {}); throw err; }
} else {
  await owned();
  await locked(async () => {
    const owner = await owned();
    if (owner.state !== 'ready') throw Error('Inicialização incompleta');
    if (owner.identity !== identity || owner.profile !== profile) throw Error('Manifesto ou perfil divergente: recrie a partir do seed');
    const preload = wrapExtensions(profile === 'vector' ? {pgcrypto, vector} : {pgcrypto});
    const db = await createWithPreload(PGlite.create.bind(PGlite), path.join(dir, 'data'), preload);
    const server = new PGLiteSocketServer({db, host: '127.0.0.1', port: 0, maxConnections: 1});
    try {
      const preloadInfo = await preload.verify(db);
      await server.start();
      console.log(JSON.stringify({socket: server.getServerConn(), task, profile, identity, preload:preloadInfo}));
      await new Promise(resolve => { process.once('SIGINT', resolve); process.once('SIGTERM', resolve); });
    } finally { await server.stop(); await db.close(); }
  });
}
