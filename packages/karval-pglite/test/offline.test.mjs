import { test } from 'node:test';
import { PGlite } from '@electric-sql/pglite';
import { pgcrypto } from '@electric-sql/pglite/contrib/pgcrypto';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import * as fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const cli = path.join(root, 'lab.mjs');
const run = (...args) => spawnSync(process.execPath, [cli, ...args], {encoding:'utf8'});
test('seed, perfis e posse sem socket', {timeout:120000}, async () => {
 const ws=await fs.mkdtemp(path.join(os.tmpdir(),'kv-off-'));
 try {
  const a=run('init',ws,'a'), b=run('init',ws,'b');
  assert.equal(a.status,0,a.stderr); assert.equal(b.status,0,b.stderr);
  const one=JSON.parse(a.stdout), two=JSON.parse(b.stdout);
  assert.equal(one.identity,two.identity); assert.equal(one.seed,two.seed); assert.match(one.version,/PostgreSQL 18/);
  assert.notEqual(run('init',ws,'a').status,0);
  const partial = run('init',ws,'partial'); assert.equal(partial.status,0,partial.stderr);
  const markerPath=path.join(ws,'.karval-pglite','partial','owner.json');
  const marker=JSON.parse(await fs.readFile(markerPath)); assert.equal(marker.state,'ready');
  marker.state='initializing'; await fs.writeFile(markerPath,JSON.stringify(marker));
  const refused=run('serve',ws,'partial'); assert.notEqual(refused.status,0); assert.match(refused.stderr,/Inicialização incompleta/);
  assert.equal(run('teardown',ws,'partial').status,0);
  for (const name of ['a','b']) {
   const db=await PGlite.create(path.join(ws,'.karval-pglite',name,'data'),{extensions:{pgcrypto}});
   try {
    assert.equal((await db.query('select count(*)::int as n from lab.fixture')).rows[0].n,1);
    await db.exec("insert into lab.fixture values ('00000000-0000-4000-8000-000000000002', '{}', '2024-01-01Z')");
   } finally { await db.close(); }
  }
  const reopened=await PGlite.create(path.join(ws,'.karval-pglite','a','data'),{extensions:{pgcrypto}});
  try { assert.equal((await reopened.query('select count(*)::int as n from lab.fixture')).rows[0].n,2); } finally { await reopened.close(); }
  const v=run('init',ws,'v','vector'); assert.equal(v.status,0,v.stderr);
  const external=path.join(ws,'external'); await fs.mkdir(external);
  await fs.symlink(external,path.join(ws,'.karval-pglite','link'));
  assert.notEqual(run('serve',ws,'link').status,0);
  assert.deepEqual(await fs.readdir(external),[]);
  assert.notEqual(run('teardown',ws,'link').status,0);
  assert.deepEqual(await fs.readdir(external),[]);
  await fs.mkdir(path.join(ws,'.karval-pglite','other'));
  assert.notEqual(run('teardown',ws,'other').status,0);
  assert.notEqual(run('teardown',ws,'../other').status,0);
  assert.equal(run('teardown',ws,'a').status,0);
  assert.ok(await fs.stat(path.join(ws,'.karval-pglite','b','owner.json')));
  assert.equal(run('teardown',ws,'b').status,0); assert.equal(run('teardown',ws,'v').status,0);
 } finally { await fs.rm(ws,{recursive:true,force:true}); }
});
