import { readFile } from 'node:fs/promises';
import { PGlite } from '@electric-sql/pglite';

const db = new PGlite();
try {
  for (const file of ['database/ddl/base/0004_public_id.sql', 'database/candidates/domain/0011_identity.sql', 'database/candidates/domain/test_identity.sql']) {
    await db.exec(await readFile(file, 'utf8'));
    console.log(`PASS ${file}`);
  }
  const result = await db.query("select count(*)::int as n from domain_candidate.entity");
  if (result.rows[0].n !== 0) throw new Error('fixture rollback failed');
  console.log('PASS fixture rollback');
} finally {
  await db.close();
}
