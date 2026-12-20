import { createHash } from 'node:crypto';
import * as fs from 'node:fs/promises';
import path from 'node:path';

const sha = data => createHash('sha256').update(data).digest('hex');

// npm ci verifies tarball integrity; this additionally rejects a changed lock, pins,
// or installed package version before opening a database.
export async function validatePackage(manifest, baseDir) {
  const lockBytes = await fs.readFile(path.join(baseDir, 'package-lock.json'));
  if (sha(lockBytes) !== manifest.lockfileSha256) throw Error('Lockfile divergente');
  const lock = JSON.parse(lockBytes);
  const pkg = JSON.parse(await fs.readFile(path.join(baseDir, 'package.json')));
  if (process.version !== `v${manifest.node}` || pkg.engines?.node !== manifest.node || lock.packages[''].engines?.node !== manifest.node) throw Error('Versão Node divergente');
  if (JSON.stringify(Object.entries(pkg.dependencies).sort()) !== JSON.stringify(Object.entries(manifest.dependencies).sort()) || JSON.stringify(Object.entries(lock.packages[''].dependencies).sort()) !== JSON.stringify(Object.entries(manifest.dependencies).sort())) throw Error('Dependências divergentes do lockfile');
  const dependencies = {};
  for (const [name, version] of Object.entries(manifest.dependencies)) {
    const entry = lock.packages[`node_modules/${name}`];
    if (!/^\d+\.\d+\.\d+$/.test(version) || entry?.version !== version || !entry.integrity) throw Error(`Pin ou integridade ausente: ${name}`);
    const installed = JSON.parse(await fs.readFile(path.join(baseDir, 'node_modules', name, 'package.json')));
    if (installed.name !== name || installed.version !== version) throw Error(`Dependência instalada divergente: ${name}`);
    dependencies[name] = {version, integrity: entry.integrity};
  }
  return {node: manifest.node, lockfileSha256: manifest.lockfileSha256, dependencies};
}

export async function loadAssets(manifest, baseDir) {
  const item = manifest.seed;
  if (!item || !item.file || !item.origin || !item.version || !item.license || !/^[a-f0-9]{64}$/.test(item.sha256 || '')) throw Error('Metadados do asset incompletos');
  const root = await fs.realpath(path.join(baseDir, 'assets'));
  let file;
  try { file = await fs.realpath(path.join(baseDir, item.file)); } catch (e) { throw Error(`Asset ausente: ${item.file}`, {cause:e}); }
  if (!file.startsWith(root + path.sep)) throw Error('Asset fora do diretório permitido');
  const seed = await fs.readFile(file);
  if (sha(seed) !== item.sha256) throw Error(`Hash do asset divergente: ${item.file}`);
  return {seed, identity: {...item}};
}

// PGlite invokes extension setup sequentially and consumes each setup's
// sharedPreloadLibraries. Keep the union stable, deduplicated and observable.
export function wrapExtensions(extensions) {
  const requests = new Map();
  const wrapped = {};
  const ordered = Object.entries(extensions).sort(([a], [b]) => a.localeCompare(b, 'en'));
  let completed = 0;
  for (const [key, extension] of ordered) {
    wrapped[key] = {...extension, async setup(...args) {
      const result = await extension.setup(...args);
      for (const name of result.sharedPreloadLibraries ?? []) {
        if (typeof name !== 'string' || !/^[a-zA-Z_][a-zA-Z0-9_]*$/.test(name)) throw Error(`Preload inválido ou conflitante: ${name}; REQUIRES_PG18`);
        const lower = name.toLowerCase();
        if (requests.has(lower) && requests.get(lower) !== name) throw Error(`Preload conflitante: ${name}; REQUIRES_PG18`);
        if (!requests.has(lower)) requests.set(lower, name);
      }
      completed++;
      const names = [...requests.values()].sort();
      // PGlite 0.5.17 writes the array unquoted into postgresql.conf.
      // Quote the validated union as one config value in the last setup.
      const value = names.length > 1 ? [`'${names.join(',')}'`] : names;
      return {...result, sharedPreloadLibraries: completed === ordered.length ? value : []};
    }};
  }
  return {extensions: wrapped, requested() { return [...requests.values()].sort(); }, async verify(db) {
    const required = [...requests.values()].sort();
    const rows = (await db.query('SHOW shared_preload_libraries')).rows;
    const actual = (rows[0]?.shared_preload_libraries || '').split(',').map(x => x.trim()).filter(Boolean);
    for (const name of required) if (!actual.includes(name)) throw Error(`Preload não carregado: ${name}; REQUIRES_PG18`);
    return {required, actual};
  }};
}

// A generic PGlite startup error cannot establish which library caused it.
export async function createWithPreload(create, dataDir, preload) {
  try {
    return await create(dataDir, {extensions: preload.extensions});
  } catch (cause) {
    const requested = preload.requested();
    if (!requested.length) throw cause;
    throw Error(`Inicialização falhou com preload solicitado (${requested.join(', ')}); causa não determinada; REQUIRES_PG18`, {cause});
  }
}
