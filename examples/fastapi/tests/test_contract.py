import copy
import json
import subprocess
import tempfile
import shutil
import sys
import time
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import Item, ItemCreate, MockGateway, Operation, create_app

ROOT = Path(__file__).resolve().parents[1]
A = {"Authorization": "Bearer mock-a"}
B = {"Authorization": "Bearer mock-b"}


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.store = MockGateway()
        self.client = TestClient(create_app(store=self.store), raise_server_exceptions=False)

    def test_create_replay_conflict_and_validation(self):
        headers = {**A, "Idempotency-Key": "one"}
        first = self.client.post('/v1/items', headers=headers, json={"name": "Novo"})
        replay = self.client.post('/v1/items', headers=headers, json={"name": "Novo", "metadata": None})
        self.assertEqual(first.status_code, 201)
        self.assertEqual(first.json(), replay.json())
        self.assertEqual(self.client.get('/v1/items/' + first.json()['public_ref'], headers=A).json(), first.json())
        self.assertEqual(self.client.post('/v1/items', headers=headers, json={"name": "Outro"}).status_code, 409)
        self.assertEqual(self.client.post('/v1/items', headers=A, json={"name": "Novo"}).status_code, 422)
        self.assertEqual(self.client.post('/v1/items', headers=headers, json={"name": None}).status_code, 422)
        self.assertEqual(len(self.store.items), 5)

    def test_auth_and_scope_non_disclosure(self):
        self.assertEqual(self.client.get('/v1/items').status_code, 401)
        self.assertEqual(self.client.get('/v1/items', headers={"Authorization": "Bearer mock-none"}).status_code, 403)
        self.assertEqual(self.client.post('/v1/items', headers={"Authorization": "Bearer mock-a-read", "Idempotency-Key": "k"}, json={"name": "x"}).status_code, 403)
        hidden = self.client.get('/v1/items', headers=B).json()['items'][0]['public_ref']
        one = self.client.get('/v1/items/' + hidden, headers=A)
        two = self.client.get('/v1/items/missing', headers=A)
        self.assertEqual(one.status_code, 404)
        self.assertEqual({k: v for k, v in one.json().items() if k != 'request_id'}, {k: v for k, v in two.json().items() if k != 'request_id'})
        self.assertEqual(one.json()['request_id'], one.headers['X-Request-ID'])

    def test_pagination_filters_and_unknown(self):
        first = self.client.get('/v1/items?limit=2', headers=A).json()
        second = self.client.get('/v1/items', headers=A, params={"limit": 2, "cursor": first['next_cursor']}).json()
        self.assertEqual(len(first['items']), 2)
        self.assertEqual(len(second['items']), 1)
        self.assertIsNone(second['next_cursor'])
        self.assertEqual(len({x['public_ref'] for x in first['items'] + second['items']}), 3)
        for headers, params in [(B, {"cursor": first['next_cursor']}), (A, {"cursor": first['next_cursor'], "name": "Item 1"}), (A, {"cursor": "bad!"})]:
            self.assertEqual(self.client.get('/v1/items', headers=headers, params=params).status_code, 422)
        self.assertEqual(self.client.get('/v1/items?name=missing', headers=A).json(), {"items": [], "next_cursor": None})
        self.store.unavailable = True
        for path in ('/v1/items', '/v1/items/missing', '/v1/operations/missing'):
            response = self.client.get(path, headers=A)
            self.assertEqual((response.status_code, response.json()['code']), (503, 'unavailable'))

    def test_async_operation_and_isolation(self):
        item = self.client.get('/v1/items', headers=A).json()['items'][0]
        response = self.client.post('/v1/items/' + item['public_ref'] + '/enrich', headers=A)
        self.assertEqual(response.status_code, 202)
        location = response.headers['location']
        self.assertEqual(self.client.get(location, headers=A).json(), response.json())
        self.assertEqual(self.client.get(location, headers=B).status_code, 404)
        self.assertEqual(self.client.get('/v1/operations/missing', headers=A).status_code, 404)
        self.assertEqual(Operation.model_validate(response.json()).status, 'pending')

    def test_sessions_reset_delay_and_production(self):
        other = MockGateway()
        self.assertEqual(self.store.items, other.items)
        self.client.post('/v1/items', headers={**A, 'Idempotency-Key': 'new'}, json={'name': 'changed'})
        self.assertNotEqual(self.store.items, other.items)
        self.store.reset()
        self.assertEqual(self.store.items, other.items)
        self.store.delay = .03
        start = time.monotonic()
        self.client.get('/v1/items', headers=A)
        self.assertGreaterEqual(time.monotonic() - start, .02)
        with self.assertRaises(RuntimeError):
            create_app(environment='production')
        self.assertNotIn('/reset', create_app().openapi()['paths'])

    def test_pydantic_presence_null_serialization_and_error_paths(self):
        created = ItemCreate.model_validate({'name': 'Exemplo'})
        self.assertEqual(created.model_dump(mode='json'), {'name': 'Exemplo', 'metadata': None})
        explicit = ItemCreate.model_validate({'name': 'Exemplo', 'metadata': None})
        self.assertNotIn('metadata', created.model_fields_set)
        self.assertIn('metadata', explicit.model_fields_set)
        self.assertNotIn('metadata', created.model_dump(mode='json', exclude_unset=True))
        self.assertIsNone(explicit.model_dump(mode='json', exclude_unset=True)['metadata'])
        item_data = {'public_ref': 'itm_00000000-0000-0000-0000-000000000001',
                     'name': 'Exemplo', 'metadata': None, 'created_at': '2026-01-01T00:00:00Z'}
        item = Item.model_validate(item_data)
        serialized = item.model_dump(mode='json')
        self.assertIn('metadata', serialized)
        self.assertIsNone(serialized['metadata'])
        self.assertEqual(Item.model_validate(serialized), item)
        missing = dict(item_data)
        del missing['metadata']
        with self.assertRaises(ValidationError) as exc:
            Item.model_validate(missing)
        self.assertEqual(exc.exception.errors()[0]['loc'], ('metadata',))
        self.assertEqual(exc.exception.errors()[0]['type'], 'missing')
        with self.assertRaises(ValidationError) as exc:
            ItemCreate.model_validate({'name': None})
        self.assertEqual(exc.exception.errors()[0]['loc'], ('name',))
        self.assertEqual(exc.exception.errors()[0]['type'], 'string_type')

    def test_mock_app_instances_and_reset_are_independent(self):
        app1, app2 = create_app(), create_app()
        client1, client2 = TestClient(app1), TestClient(app2)
        before1 = client1.get('/v1/items', headers=A).json()
        before2 = client2.get('/v1/items', headers=A).json()
        self.assertEqual(before1, before2)
        response = client1.post('/v1/items', headers={**A, 'Idempotency-Key': 'session'}, json={'name': 'Somente sessão 1'})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(client2.get('/v1/items', headers=A).json(), before2)
        app1.state.gateway.reset()
        self.assertEqual(client1.get('/v1/items', headers=A).json(), before1)
        self.assertEqual(client2.get('/v1/items', headers=A).json(), before2)
        self.assertEqual(client1.post('/reset', headers=A).status_code, 404)
        for environment in ('production', 'prod', 'PRODUCTION'):
            with self.subTest(environment=environment), self.assertRaises(RuntimeError):
                create_app(environment=environment)

    def test_pydantic_and_snapshot(self):
        with self.assertRaises(ValidationError):
            ItemCreate.model_validate({'name': None})
        with self.assertRaises(ValidationError):
            Item.model_validate({'public_ref': 'bad', 'name': 'x'})
        schema = create_app().openapi()
        snapshot = json.loads((ROOT / 'openapi.json').read_text())
        self.assertEqual(snapshot, schema)
        for method, path, operation in [('post', '/v1/items', 'createItem'), ('get', '/v1/items', 'listItems'), ('get', '/v1/items/{public_ref}', 'getItem'), ('get', '/v1/operations/{public_ref}', 'getOperation')]:
            self.assertEqual(schema['paths'][path][method]['operationId'], operation)
        self.assertIn('public_ref', schema['components']['schemas']['Item']['required'])
        altered = copy.deepcopy(snapshot)
        altered['paths']['/v1/items']['post']['operationId'] = 'renamed'
        self.assertNotEqual(altered, schema)
        result = subprocess.run([sys.executable, str(ROOT / 'scripts/openapi.py')], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'scripts').mkdir()
            shutil.copy(ROOT / 'app.py', root / 'app.py')
            shutil.copy(ROOT / 'fixtures.py', root / 'fixtures.py')
            shutil.copy(ROOT / 'fixtures.json', root / 'fixtures.json')
            shutil.copy(ROOT / 'scripts/openapi.py', root / 'scripts/openapi.py')
            (root / 'openapi.json').write_text(json.dumps(altered, ensure_ascii=False, sort_keys=True, indent=2) + '\n')
            result = subprocess.run([sys.executable, str(root / 'scripts/openapi.py')], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('operationId', result.stderr)
            self.assertIn('renamed', result.stderr)


if __name__ == '__main__':
    unittest.main()
