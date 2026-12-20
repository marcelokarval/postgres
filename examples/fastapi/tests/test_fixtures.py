import asyncio
import copy
import sys
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import APIError, MockGateway, Operation, TOKENS, create_app, ref
from fixtures import Catalogue, install_scenario, load_catalogue

A = {'Authorization': 'Bearer mock-a'}
B = {'Authorization': 'Bearer mock-b'}


class FixtureTests(unittest.TestCase):
    def test_catalogue_positive_and_invalid_references(self):
        catalog = load_catalogue()
        self.assertEqual(catalog.version, 1)
        self.assertGreaterEqual(len(catalog.scenarios), 15)
        for scenario in catalog.scenarios:
            with self.subTest(scenario=scenario.id):
                one, two = MockGateway(), MockGateway()
                _, ids1 = install_scenario(one, scenario.id)
                _, ids2 = install_scenario(two, scenario.id)
                self.assertEqual((ids1, one.items, one.lifecycle), (ids2, two.items, two.lifecycle))
                one.reset()
                self.assertNotEqual(id(one.items), id(two.items))
        raw = catalog.model_dump(mode='json')
        for mutate in ('component', 'relation', 'volume', 'scope'):
            invalid = copy.deepcopy(raw)
            if mutate == 'component': invalid['scenarios'][0]['components'] = ['unknown']
            if mutate == 'relation': invalid['components']['linked_visible']['items'][0]['relation'] = 'absent'
            if mutate == 'volume': invalid['scenarios'][0]['volume'] = 99
            if mutate == 'scope': invalid['scenarios'][0]['scope'] = 'workspace-b'
            with self.subTest(mutate=mutate), self.assertRaises(ValidationError):
                Catalogue.model_validate(invalid)
        with self.assertRaisesRegex(ValueError, 'unknown scenario'):
            catalog.scenario('not-a-scenario')

    def test_each_manifest_expectation(self):
        for scenario in load_catalogue().scenarios:
            with self.subTest(scenario=scenario.id):
                store = MockGateway()
                _, ids = install_scenario(store, scenario.id)
                client = TestClient(create_app(store=store))
                response = None
                error_code = None
                if scenario.id.endswith('.unknown'):
                    store.unavailable = True
                if scenario.operation == 'createItem':
                    headers = {**A, 'Idempotency-Key': 'fixture'}
                    if scenario.id == 'create.conflict':
                        client.post('/v1/items', headers=headers, json={'name': 'Primeiro'})
                    response = client.post('/v1/items', headers=headers, json={'name': 'Segundo'})
                    status = response.status_code
                elif scenario.operation == 'listItems':
                    status = client.get('/v1/items', headers=A).status_code
                elif scenario.operation == 'getItem':
                    target = next(iter(ids.values()), 'missing')
                    response = client.get('/v1/items/' + target, headers=A)
                    status = response.status_code
                elif scenario.operation == 'getOperation':
                    operation_ref = ref('op', 'scenario')
                    if scenario.id in {'operation.pending', 'operation.terminal'}:
                        operation_status = 'completed' if scenario.id == 'operation.terminal' else 'pending'
                        store.operations[operation_ref] = ('workspace-a', Operation(public_ref=operation_ref, status=operation_status))
                    elif scenario.id == 'operation.hidden':
                        store.operations[operation_ref] = ('workspace-b', Operation(public_ref=operation_ref, status='pending'))
                    response = client.get('/v1/operations/' + operation_ref, headers=A)
                    status = response.status_code
                elif scenario.operation == 'restore':
                    store.restore(ids['deleted'])
                    status = client.get('/v1/items/' + ids['deleted'], headers=A).status_code
                else:
                    try:
                        asyncio.run(store.relation(TOKENS['mock-a'], ids['source']))
                        status = 200
                    except APIError as exc:
                        status, error_code = exc.status, exc.code
                self.assertEqual(status, scenario.expect.status)
                if scenario.expect.code:
                    self.assertEqual(response.json()['code'] if response is not None else error_code, scenario.expect.code)

    def test_visible_shared_hidden_deleted_and_restore(self):
        for scenario, key, status in [('item.visible', 'visible', 200), ('item.hidden', 'hidden', 404), ('item.shared', 'shared', 200), ('lifecycle.inactive', 'inactive', 200), ('lifecycle.deleted', 'deleted', 404)]:
            with self.subTest(scenario=scenario):
                store = MockGateway()
                _, ids = install_scenario(store, scenario)
                client = TestClient(create_app(store=store))
                self.assertEqual(client.get('/v1/items/' + ids[key], headers=A).status_code, status)
                visible = client.get('/v1/items', headers=A).json()['items']
                self.assertEqual(bool(visible), status == 200)
        store = MockGateway()
        _, ids = install_scenario(store, 'lifecycle.restored')
        store.restore(ids['deleted'])
        self.assertEqual(store.lifecycle[ids['deleted']], 'inactive')
        self.assertEqual(TestClient(create_app(store=store)).get('/v1/items/' + ids['deleted'], headers=A).status_code, 200)
        related = asyncio.run(store.relation(TOKENS['mock-a'], ids['deleted']))
        self.assertIsNotNone(related)
        self.assertEqual(related.public_ref, ids['visible'])
        self.assertEqual(store.lifecycle[ids['deleted']], 'inactive')
        with self.assertRaises(ValueError): store.restore(ids['deleted'])

    def test_relations_authorized_hidden_missing_unknown(self):
        for scenario, present in [('relation.visible', True), ('relation.hidden', False)]:
            store = MockGateway()
            _, ids = install_scenario(store, scenario)
            found = asyncio.run(store.relation(TOKENS['mock-a'], ids['source']))
            self.assertEqual(found is not None, present)
            store.relations.pop(ids['source'])
            self.assertIsNone(asyncio.run(store.relation(TOKENS['mock-a'], ids['source'])))
            store.unavailable = True
            with self.assertRaises(APIError) as cm:
                asyncio.run(store.relation(TOKENS['mock-a'], ids['source']))
            self.assertEqual(cm.exception.status, 503)

    def test_fixture_pagination_and_unknown_http(self):
        store = MockGateway()
        _, ids = install_scenario(store, 'list.pages')
        client = TestClient(create_app(store=store))
        one = client.get('/v1/items?limit=2', headers=A).json()
        two = client.get('/v1/items', headers=A, params={'limit': 2, 'cursor': one['next_cursor']}).json()
        self.assertEqual({item['public_ref'] for item in one['items'] + two['items']}, set(ids.values()))
        self.assertIsNone(two['next_cursor'])
        self.assertEqual(client.get('/v1/items', headers=B, params={'cursor': one['next_cursor']}).status_code, 422)
        store.unavailable = True
        response = client.get('/v1/items/' + next(iter(ids.values())), headers=A)
        self.assertEqual((response.status_code, response.json()['code']), (503, 'unavailable'))


if __name__ == '__main__': unittest.main()
