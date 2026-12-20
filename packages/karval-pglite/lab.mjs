import { PGlite } from '@electric-sql/pglite';
import { PGLiteSocketServer } from '@electric-sql/pglite-socket';
import { pgcrypto } from '@electric-sql/pglite/contrib/pgcrypto';
import { vector } from '@electric-sql/pglite-pgvector';
import { createHash, randomUUID } from 'node:crypto';
import * as fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const seed = await fs.readFile(path.join(here, 'assets/seed.sql'));
const sha = data => createHash('sha256').update(data).digest('hex');
const manifest = JSON.parse(await fs.readFile(path.join(here, 'manifest.json')));
if (process.version !== `v${manifest.node}`) throw Error(`Node requerido: ${manifest.node}; atual: ${process.version}`);
if (sha(seed) !== manifest.seed.sha256) throw Error('Hash da fixture divergente');
if (sha(await fs.readFile(path.join(here, 'package-lock.json'))) !== manifest.lockfileSha256) throw Error('Hash do lockfile divergente');
const [command, workspaceArg, task, profile = 'core'] = process.argv.slice(2);
if (!['init', 'serve', 'teardown'].includes(command) || !workspaceArg || !/^[a-zA-Z0-9][a-zA-Z0-9_-]{0,39}$/.test(task || '')) throw Error('Uso: node lab.mjs init|serve|teardown WORKSPACE TAREFA [core|vector]');
if (!['core', 'vector'].includes(profile)) throw Error('Perfil desconhecido');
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
const identity = sha(JSON.stringify({ manifest, profile }));
if (command === 'init') {
  await fs.mkdir(root, { mode: 0o700, recursive: true }); await checkDir(root);
  await fs.mkdir(dir, { mode: 0o700 });
  try {
    await locked(async () => {
      const owner = {format:1, workspace, task, owner: randomUUID(), profile, identity, state:'initializing'};
      const initialPath = path.join(dir, 'owner.initializing.tmp');
      await fs.writeFile(initialPath, JSON.stringify(owner)+'\n', {flag:'wx', mode:0o600});
      await fs.rename(initialPath, markerPath);
      let version;
      const db = await PGlite.create(path.join(dir, 'data'), {extensions: profile === 'vector' ? {pgcrypto, vector} : {pgcrypto}});
      try {
        await db.exec('CREATE EXTENSION IF NOT EXISTS pgcrypto;');
        if (profile === 'vector') await db.exec('CREATE EXTENSION IF NOT EXISTS vector;');
        await db.exec(seed.toString());
        version = (await db.query('select version()')).rows[0].version;
      } finally { await db.close(); }
      owner.state = 'ready';
      const readyPath = path.join(dir, 'owner.ready.tmp');
      await fs.writeFile(readyPath, JSON.stringify(owner)+'\n', {flag:'wx', mode:0o600});
      await fs.rename(readyPath, markerPath);
      console.log(JSON.stringify({task, profile, identity, seed: manifest.seed.sha256, version}));
    });
  } catch (err) { console.error('Inicialização incompleta: remova com teardown após verificar o marcador.'); throw err; }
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
    const db = await PGlite.create(path.join(dir, 'data'), {extensions: profile === 'vector' ? {pgcrypto, vector} : {pgcrypto}});
    const server = new PGLiteSocketServer({db, host: '127.0.0.1', port: 0, maxConnections: 1});
    try {
      await server.start();
      console.log(JSON.stringify({socket: server.getServerConn(), task, profile, identity}));
      await new Promise(resolve => { process.once('SIGINT', resolve); process.once('SIGTERM', resolve); });
    } finally { await server.stop(); await db.close(); }
  });
}
