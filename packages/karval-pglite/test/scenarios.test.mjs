import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawn, spawnSync } from 'node:child_process';
import * as fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { PGlite } from '@electric-sql/pglite';
import { pgcrypto } from '@electric-sql/pglite/contrib/pgcrypto';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const cli = path.join(root, 'lab.mjs');
const run = (...args) => spawnSync(process.execPath, [cli, ...args], {encoding:'utf8'});
async function count(ws, task) {
 const db = await PGlite.create(path.join(ws,'.karval-pglite',task,'data'),{extensions:{pgcrypto}});
 try { return (await db.query('select count(*)::int as n from lab.fixture')).rows[0].n; } finally { await db.close(); }
}
async function serve(ws, task) {
 const p = spawn(process.execPath,[cli,'serve',ws,task],{stdio:['ignore','pipe','pipe']});
 let errors=''; p.stderr.on('data',b=>errors+=b);
 p.endpoint=await new Promise((resolve,reject)=>{p.stdout.once('data',b=>resolve(JSON.parse(b).socket)); p.once('exit',c=>reject(Error(`${c}: ${errors}`))); setTimeout(()=>reject(Error('timeout')),30000).unref();});
 return p;
}
async function stop(p) { const done=new Promise(r=>p.once('exit',r)); p.kill('SIGTERM'); await done; }
test('T1 cenários isolados e snapshots', {timeout:180000}, async t=>{
 const tmp=await fs.mkdtemp(path.join(os.tmpdir(),'lab-scenarios-'));
 const a=path.join(tmp,'worktree-a'), b=path.join(tmp,'worktree-b'), snap=path.join(tmp,'snapshot'); await fs.mkdir(a); await fs.mkdir(b);
 try {
  await t.test('BR-ISOLATE-OK',async()=>{
   for (const ws of [a,b]) { const r=run('init',ws,'same'); assert.equal(r.status,0,r.stderr); }
   assert.notEqual(await fs.realpath(path.join(a,'.karval-pglite','same')),await fs.realpath(path.join(b,'.karval-pglite','same')));
   assert.equal(await count(a,'same'),await count(b,'same'));
   const x=await serve(a,'same'), y=await serve(b,'same'); try {assert.notEqual(x.endpoint,y.endpoint);} finally {await stop(x); await stop(y);}
  });
  await t.test('BR-ISOLATE-EX',async()=>{
   const unmarked=path.join(a,'.karval-pglite','unmarked'); await fs.mkdir(unmarked); await fs.writeFile(path.join(unmarked,'keep'),'keep');
   assert.notEqual(run('teardown',a,'unmarked').status,0);
   assert.equal(await fs.readFile(path.join(unmarked,'keep'),'utf8'),'keep'); assert.equal(await count(b,'same'),1);
   const copy=path.join(tmp,'package-copy'); await fs.mkdir(copy); await fs.mkdir(path.join(copy,'assets'));
   for (const name of ['lab.mjs','assets.mjs','manifest.json','package.json','package-lock.json','assets/seed.sql']) await fs.copyFile(path.join(root,name),path.join(copy,name));
   await fs.symlink(path.join(root,'node_modules'),path.join(copy,'node_modules'));
   for (const [i,name] of ['manifest.json','package-lock.json','assets/seed.sql'].entries()) {
    const task=`broken${i}`, init=run('init',a,task); assert.equal(init.status,0,init.stderr);
    const file=path.join(copy,name), original=await fs.readFile(file); await fs.writeFile(file,'corrupt');
    const invoke=(name)=>spawnSync(process.execPath,[path.join(copy,'lab.mjs'),'teardown',a,name],{encoding:'utf8'});
    assert.notEqual(invoke('unmarked').status,0); assert.equal(await fs.readFile(path.join(unmarked,'keep'),'utf8'),'keep');
    const removed=invoke(task); assert.equal(removed.status,0,removed.stderr);
    await fs.writeFile(file,original);
   }
   assert.equal(await count(b,'same'),1);
  });
  await t.test('BR-SEED-OK',async()=>{
   const db=await PGlite.create(path.join(a,'.karval-pglite','same','data'),{extensions:{pgcrypto}});
   try { await db.exec("insert into lab.fixture values ('00000000-0000-4000-8000-000000000099','{}','2024-01-01Z')"); } finally { await db.close(); }
   const out=run('snapshot',a,'same','core',snap); assert.equal(out.status,0,out.stderr);
   const r=run('init',b,'restored','core',snap); assert.equal(r.status,0,r.stderr); assert.equal(JSON.parse(r.stdout).source,'snapshot');
   assert.equal(await count(a,'same'),2); assert.equal(await count(b,'restored'),2);
  });
  await t.test('BR-SEED-EX',async()=>{
   const f=path.join(snap,'snapshot.json'), m=JSON.parse(await fs.readFile(f)); m.identity='previous-manifest'; await fs.writeFile(f,JSON.stringify(m));
   const r=run('init',b,'rebuilt','core',snap); assert.equal(r.status,0,r.stderr); assert.match(r.stderr,/Snapshot descartado/); assert.equal(JSON.parse(r.stdout).source,'seed'); assert.equal(await count(b,'rebuilt'),1);
  });
  await t.test('BR-LABEARLY-OK',async()=>{
   const r=run('init',a,'early'); assert.equal(r.status,0,r.stderr); assert.equal(JSON.parse(r.stdout).level,'T1'); assert.equal(await count(a,'early'),1);
   const db=await PGlite.create(path.join(a,'.karval-pglite','early','data'),{extensions:{pgcrypto}});
   try { await db.exec('create function lab.fixture_count() returns bigint language sql as $$ select count(*) from lab.fixture $$'); assert.equal(Number((await db.query('select lab.fixture_count() as n')).rows[0].n),1); } finally { await db.close(); }
  });
  await t.test('BR-LABEARLY-EX',async()=>{
   const m=JSON.parse(await fs.readFile(path.join(root,'manifest.json'))); assert.equal(m.classifications['concorrencia-workers-restore-io'],'REQUIRES_PG18'); assert.notEqual(m.classifications['paridade-pg18'],'SUPPORTED');
  });
 } finally { await fs.rm(tmp,{recursive:true,force:true}); }
});
