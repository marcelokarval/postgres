import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { PGlite } from '@electric-sql/pglite';
import { pg_stat_statements } from '@electric-sql/pglite/contrib/pg_stat_statements';
import { pgcrypto } from '@electric-sql/pglite/contrib/pgcrypto';
import { loadAssets, validatePackage, wrapExtensions, createWithPreload } from '../assets.mjs';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const manifest = JSON.parse(await fs.readFile(path.join(root, 'manifest.json')));
async function copyFixture() {
  const dir = await fs.mkdtemp(path.join(os.tmpdir(), 'karval-assets-'));
  await fs.cp(path.join(root,'assets'), path.join(dir,'assets'), {recursive:true});
  for (const file of ['package.json','package-lock.json']) await fs.copyFile(path.join(root,file),path.join(dir,file));
  await fs.symlink(path.join(root,'node_modules'),path.join(dir,'node_modules'));
  return dir;
}
test('BR-KARVALPKG-OK T1: pins e integridade registrados, inicializações reproduzíveis', {timeout:60000}, async () => {
  const info = await validatePackage(manifest,root);
  assert.equal(info.node,manifest.node);
  for (const item of Object.values(info.dependencies)) assert.match(item.integrity,/^sha512-/);
  const {seed} = await loadAssets(manifest,root);
  for (let i=0;i<2;i++) {
    const db=await PGlite.create();
    try { await db.exec(seed.toString()); assert.equal((await db.query('select count(*)::int n from lab.fixture')).rows[0].n,1); }
    finally { await db.close(); }
  }
});
test('BR-KARVALPKG-EX T1: dependência divergente falha antes da inicialização', async () => {
  const dir=await copyFixture();
  try { const pkg=JSON.parse(await fs.readFile(path.join(dir,'package.json'))); pkg.dependencies['@electric-sql/pglite']='0.0.0'; await fs.writeFile(path.join(dir,'package.json'),JSON.stringify(pkg)); await assert.rejects(validatePackage(manifest,dir),/Dependências divergentes/); }
  finally { await fs.rm(dir,{recursive:true,force:true}); }
});
test('BR-LABASSET-OK T1: identidade rastreada e SQL aplicado', {timeout:60000}, async () => {
  const {seed,identity}=await loadAssets(manifest,root);
  assert.ok(identity.origin && identity.version && identity.license && identity.sha256);
  const db=await PGlite.create();
  try { await db.exec(seed.toString()); assert.equal((await db.query('select count(*)::int n from lab.fixture')).rows[0].n,1); }
  finally { await db.close(); }
});
test('BR-LABASSET-EX T1: asset ausente e divergente falham', async () => {
  const dir=await copyFixture();
  try { await fs.writeFile(path.join(dir,'assets/seed.sql'),'alterado'); await assert.rejects(loadAssets(manifest,dir),/Hash do asset divergente/); await fs.unlink(path.join(dir,'assets/seed.sql')); await assert.rejects(loadAssets(manifest,dir),/Asset ausente/); }
  finally { await fs.rm(dir,{recursive:true,force:true}); }
});
test('BR-LABPRELOAD-OK T1: duas bibliotecas reais, persistência e reinício', {timeout:60000}, async () => {
  const dir=await fs.mkdtemp(path.join(os.tmpdir(),'karval-preload-'));
  const crypto={...pgcrypto,setup:async(...args)=>({...await pgcrypto.setup(...args),sharedPreloadLibraries:['pgcrypto']})};
  try {
    for (let i=0;i<2;i++) {
      const wrapped=wrapExtensions({pgcrypto:crypto,pg_stat_statements});
      const db=await PGlite.create(path.join(dir,'data'),{extensions:wrapped.extensions});
      try {
        const result=await wrapped.verify(db);
        assert.deepEqual(result.required,['pg_stat_statements','pgcrypto']);
        assert.deepEqual([...result.actual].sort(),result.required);
        await db.exec('CREATE EXTENSION IF NOT EXISTS pgcrypto; CREATE EXTENSION IF NOT EXISTS pg_stat_statements');
        const digest=(await db.query("select encode(digest('abc','sha256'),'hex') digest")).rows[0].digest;
        assert.equal(digest,'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad');
        assert.ok((await db.query('select count(*)::int n from pg_stat_statements')).rows[0].n>0);
      } finally { await db.close(); }
    }
  } finally { await fs.rm(dir,{recursive:true,force:true}); }
});
test('BR-LABPRELOAD-EX T1: conflito e biblioteca não carregada falham', {timeout:60000}, async () => {
  const wrap=wrapExtensions({a:{setup:async()=>({sharedPreloadLibraries:['foo']})},b:{setup:async()=>({sharedPreloadLibraries:['FOO']})}});
  await wrap.extensions.a.setup(); await assert.rejects(wrap.extensions.b.setup(),/conflitante.*REQUIRES_PG18/);
  await assert.rejects(wrap.verify({query:async()=>({rows:[{shared_preload_libraries:''}]})}),/não carregado.*REQUIRES_PG18/);
  const missing=wrapExtensions({missing:{name:'missing',setup:async()=>({sharedPreloadLibraries:['karval_missing_library']})}});
  await assert.rejects(createWithPreload(PGlite.create.bind(PGlite), undefined, missing), err => {
    assert.match(err.message,/karval_missing_library.*REQUIRES_PG18/);
    assert.match(err.cause.message,/failed to initialize/i);
    return true;
  });
  const original=Error('outro erro');
  await assert.rejects(createWithPreload(async()=>{throw original;}, undefined, wrapExtensions({})), err=>err===original);
});
