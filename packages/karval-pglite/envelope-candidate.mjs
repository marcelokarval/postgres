import { readFile } from 'node:fs/promises';
import { PGlite } from '@electric-sql/pglite';

const db = new PGlite();
try {
  for (const file of ['database/ddl/base/0006_jsonb_contract_helpers.sql', 'database/ddl/base/0007_search_normalization.sql', 'database/candidates/jsonb/0013_jsonb.sql', 'database/candidates/jsonb/0015_envelope.sql', 'database/candidates/jsonb/test_envelope.sql']) {
    await db.exec(await readFile(file, 'utf8'));
    console.log(`PASS ${file}`);
  }
} finally {
  await db.close();
}
