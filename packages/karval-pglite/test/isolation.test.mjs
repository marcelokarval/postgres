import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import * as fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const cli = path.join(root, 'lab.mjs');
function run(...args) { return spawnSync(process.execPath, [cli, ...args], {encoding:'utf8'}); }
async function serve(ws, name) {
  const child = spawn(process.execPath, [cli, 'serve', ws, name], {stdio:['ignore','pipe','pipe']});
  let errors = ''; child.stderr.on('data', b => errors += b);
  const output = await new Promise((resolve, reject) => {
    child.stdout.once('data', data => resolve(data.toString()));
    child.once('exit', code => reject(Error(`serve exit ${code}: ${errors}`)));
    setTimeout(() => reject(Error('serve timeout')), 30000).unref();
  });
  child.endpoint = JSON.parse(output).socket;
  return child;
}
async function stop(p) { const done = new Promise(resolve => p.once('exit', resolve)); p.kill('SIGTERM'); await done; }
test('BR-SOCKET-OK: Psycopg round-trip, transações e isolamento', {timeout:120000}, async (t) => {
 const ws = await fs.mkdtemp(path.join(os.tmpdir(),'kv-')); let a,b;
 try {
  for (const name of ['a','b']) { const r = run('init',ws,name); assert.equal(r.status, 0, r.stderr); }
  a=await serve(ws,'a'); b=await serve(ws,'b');
  assert.notEqual(a.endpoint, b.endpoint);
  for (const server of [a,b]) {
   const [host, port] = server.endpoint.split(':');
   const r=spawnSync('python3',[path.join(root,'test/client.py'),host,port],{encoding:'utf8',env:process.env});
   assert.equal(r.status,0,r.stderr); console.log(r.stdout.trim());
  }
  await t.test('BR-SOCKET-EX: cancelamento requer PG18', () => {
   const [host, port] = a.endpoint.split(':');
   const r = spawnSync('python3',[path.join(root,'test/cancel.py'),host,port],{encoding:'utf8',env:process.env,timeout:10000});
   assert.equal(r.status,0,r.stderr); console.log(r.stdout.trim());
  });
  assert.notEqual(run('teardown',ws,'a').status,0, 'deve recusar laboratório ativo');
  await stop(a); a=null;
  a=await serve(ws,'a');
  const [aHost,aPort]=a.endpoint.split(':');
  const persisted=spawnSync('python3',['-c',"import psycopg,sys; c=psycopg.connect(host=sys.argv[1],port=sys.argv[2],dbname='postgres',user='postgres'); assert c.execute(\"select payload from lab.fixture where id='00000000-0000-4000-8000-000000000002'\").fetchone() == ({'test': 'sintético', 'n': 7},); c.close()",aHost,aPort],{encoding:'utf8',env:process.env});
  assert.equal(persisted.status,0,persisted.stderr);
  await stop(a); a=null;
  assert.equal(run('teardown',ws,'a').status,0);
  assert.ok(await fs.stat(path.join(ws,'.karval-pglite','b','owner.json')));
  const [host,port]=b.endpoint.split(':');
  const verify=spawnSync('python3',['-c',"import psycopg,sys; c=psycopg.connect(host=sys.argv[1],port=sys.argv[2],dbname='postgres',user='postgres'); assert c.execute('select count(*) from lab.fixture').fetchone() == (2,); c.close()",host,port],{encoding:'utf8',env:process.env});
  assert.equal(verify.status,0,verify.stderr);
  await stop(b); b=null;
  await fs.mkdir(path.join(ws,'.karval-pglite','unmarked'));
  assert.notEqual(run('teardown',ws,'unmarked').status,0);
  assert.ok(await fs.stat(path.join(ws,'.karval-pglite','unmarked')));
  assert.equal(run('teardown',ws,'b').status,0);
 } finally { if(a) await stop(a); if(b) await stop(b); await fs.rm(ws,{recursive:true,force:true}); }
});
