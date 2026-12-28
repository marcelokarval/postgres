import { readFile } from 'node:fs/promises';
import { PGlite } from '@electric-sql/pglite';

const db = new PGlite();
try {
  for (const file of ['database/candidates/tenant/0014_pool.sql', 'database/candidates/tenant/test_pool.sql']) {
    await db.exec(await readFile(file, 'utf8'));
    console.log(`PASS ${file}`);
  }
} finally {
  await db.close();
}
