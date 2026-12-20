import { Configuration, DefaultApi, ResponseError } from '../generated/typescript/src';
const auth = 'Bearer mock-a';
const api = new DefaultApi(new Configuration({basePath: 'http://127.0.0.1:18761'}));
function check(value: unknown, message: string): asserts value { if (!value) throw new Error(message); }
async function expectError(client: DefaultApi, status: number, code: string) {
  try { await client.getItem({publicRef: 'itm_00000000-0000-0000-0000-000000000000', authorization: auth}); throw new Error('expected error'); }
  catch (e) {
    check(e instanceof ResponseError, 'expected ResponseError');
    check(e.response.status === status, 'wrong status');
    const body: {code: string; request_id: string} = await e.response.json();
    check(body.code === code && body.request_id, 'wrong error body');
  }
}
async function main() {
  const first = await api.listItems({limit: 2, authorization: auth});
  check(first.items.length === 2 && first.nextCursor, 'first page');
  const second = await api.listItems({limit: 2, cursor: first.nextCursor, authorization: auth});
  check(second.items.length === 1 && second.nextCursor === null, 'second page');
  check(new Set([...first.items, ...second.items].map(i => i.publicRef)).size === 3, 'duplicate');
  const item = await api.getItem({publicRef: first.items[0].publicRef, authorization: auth});
  check(item.metadata === null && item.createdAt instanceof Date, 'item');
  const empty = await api.listItems({name: 'no-such-item', authorization: auth});
  check(empty.items.length === 0 && empty.nextCursor === null, 'empty');
  const created = await api.createItem({idempotencyKey: 'typescript-smoke', itemCreate: {name: 'SDK TS', metadata: null}, authorization: auth});
  check(created.metadata === null, 'null');
  const accepted = await api.enrichItemRaw({publicRef: item.publicRef, authorization: auth});
  check(accepted.raw.status === 202 && accepted.raw.headers.get('location'), '202');
  const op = await accepted.value();
  check((await api.getOperation({publicRef: op.publicRef, authorization: auth})).status === 'pending', 'operation');
  await expectError(api, 404, 'not_found');
  await expectError(new DefaultApi(new Configuration({basePath: 'http://127.0.0.1:18762'})), 503, 'unavailable');
  console.log('TypeScript SDK smoke passed');
}
main().catch(e => { console.error(e); throw e; });
