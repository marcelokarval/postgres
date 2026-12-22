import asyncio
import sys
import unittest
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import APIError, MockGateway, create_app
from adapter_pool import TransactionGateway, create_adapter_app, map_error


class Connection:
    def __init__(self, pool):
        self.pool, self.context, self.closed = pool, None, False

    async def execute(self, sql, params=None):
        self.pool.events.append((sql, params))
        if params:
            self.context = params

    async def commit(self):
        self.pool.events.append(('commit', self.context))
        if self.pool.fail_commit:
            raise ConnectionError('secret commit detail')
        self.context = None

    async def rollback(self):
        self.pool.events.append(('rollback', self.context))
        self.context = None

    async def close(self):
        self.closed = True
        self.context = None
        self.pool.events.append(('discard', None))


class Pool:
    def __init__(self):
        self.events, self.fail_commit = [], False
        self.conn = Connection(self)

    async def open(self):
        self.events.append(('open', None))

    async def close(self):
        self.events.append(('close', None))

    @asynccontextmanager
    async def connection(self):
        conn = self.conn
        try:
            yield conn
        finally:
            # A real pool must discard a closed checkout rather than reuse it.
            if conn.closed:
                self.conn = Connection(self)


class Facade:
    def __init__(self):
        self.store = MockGateway()
        self.failure = None

    async def invoke(self, conn, operation, user, *args):
        assert conn.context and conn.context[:2] == (user.name, user.workspace)
        if self.failure:
            raise self.failure
        return await getattr(self.store, operation)(user, *args)


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.pool, self.facade = Pool(), Facade()
        self.client = TestClient(create_adapter_app(pool_factory=lambda: self.pool, facade=self.facade),
                                 raise_server_exceptions=False)
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        self.headers = {'Authorization': 'Bearer mock-a'}

    def test_lifespan_and_context_reuse(self):
        a = self.client.get('/v1/items', headers=self.headers)
        b = self.client.get('/v1/items', headers={'Authorization': 'Bearer mock-b'})
        self.assertEqual((a.status_code, b.status_code), (200, 200))
        contexts = [params for sql, params in self.pool.events if sql.startswith('SELECT')]
        self.assertEqual([c[:2] for c in contexts], [('alice', 'workspace-a'), ('bob', 'workspace-b')])
        self.assertEqual(contexts[0][2], a.headers['X-Request-ID'])
        self.assertIsNone(self.pool.conn.context)
        self.assertEqual(self.pool.events[0][0], 'open')
        self.client.__exit__(None, None, None)
        self.assertEqual(self.pool.events[-1][0], 'close')
        self.client.__enter__()  # balance cleanup

    def test_http_parity_sequences(self):
        with TestClient(create_app(store=MockGateway())) as mock:
            for client in (mock, self.client):
                headers = {**self.headers, 'Idempotency-Key': 'test'}
                self.assertEqual(client.get('/v1/items?name=absent', headers=self.headers).json(), {'items': [], 'next_cursor': None})
                first = client.get('/v1/items?limit=2', headers=self.headers).json()
                second = client.get('/v1/items', headers=self.headers, params={'limit': 2, 'cursor': first['next_cursor']}).json()
                self.assertEqual((len(first['items']), len(second['items']), second['next_cursor']), (2, 1, None))
                item = client.post('/v1/items', headers=headers, json={'name': 'New'})
                self.assertEqual(item.status_code, 201)
                self.assertEqual(client.get('/v1/items/' + item.json()['public_ref'], headers=self.headers).json(), item.json())
                self.assertEqual(client.post('/v1/items', headers=headers, json={'name': 'Other'}).status_code, 409)
                self.assertEqual(client.get('/v1/items/missing', headers=self.headers).status_code, 404)
        self.assertEqual(self.client.post('/v1/items/missing/enrich', headers=self.headers).status_code, 503)

    def test_auth_precedes_sql_and_errors_rollback(self):
        self.assertEqual(self.client.get('/v1/items').status_code, 401)
        self.assertEqual(self.client.get('/v1/items', headers={'Authorization': 'Bearer mock-none'}).status_code, 403)
        self.assertEqual([e[0] for e in self.pool.events], ['open'])
        self.facade.failure = ConnectionError('password SQL details')
        response = self.client.get('/v1/items', headers=self.headers)
        self.assertEqual((response.status_code, response.json()['code']), (503, 'unavailable'))
        self.assertNotIn('password', response.text)
        self.assertEqual(self.pool.events[-1][0], 'rollback')
        self.assertIsNone(self.pool.conn.context)
        self.facade.failure = RuntimeError('SELECT secret')
        response = self.client.get('/v1/items', headers=self.headers)
        self.assertEqual(response.status_code, 500)
        self.assertNotIn('secret', response.text)

    def test_commit_uncertain_discards(self):
        self.pool.fail_commit = True
        old_conn = self.pool.conn
        result = self.client.get('/v1/items', headers=self.headers)
        self.assertEqual(result.status_code, 503)
        self.assertTrue(old_conn.closed)
        self.assertIsNot(old_conn, self.pool.conn)
        self.assertEqual(self.pool.events[-1][0], 'discard')
        self.assertNotIn('rollback', [event[0] for event in self.pool.events])

    def test_partial_open_failure_attempts_close_and_preserves_error(self):
        pool = Pool()
        async def failed_open():
            pool.events.append(('partial_open', None))
            raise ValueError('open failed')
        async def failed_close():
            pool.events.append(('close_attempt', None))
            raise RuntimeError('close failed')
        pool.open, pool.close = failed_open, failed_close
        app = create_adapter_app(pool_factory=lambda: pool, facade=self.facade)
        with self.assertRaisesRegex(ValueError, 'open failed'):
            with TestClient(app):
                pass
        self.assertEqual([event[0] for event in pool.events], ['partial_open', 'close_attempt'])

    def test_failed_rollback_discards_then_new_request_uses_fresh_connection(self):
        first = self.pool.conn
        async def failed_rollback():
            raise RuntimeError('rollback failed')
        first.rollback = failed_rollback
        self.facade.failure = RuntimeError('private details')
        self.assertEqual(self.client.get('/v1/items', headers=self.headers).status_code, 500)
        self.assertTrue(first.closed)
        self.assertIsNot(first, self.pool.conn)
        self.facade.failure = None
        response = self.client.get('/v1/items', headers={'Authorization': 'Bearer mock-b'})
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(self.pool.conn.context)

    def test_failed_discard_blocks_further_checkouts(self):
        async def failed_cleanup():
            raise RuntimeError('cleanup failed')
        self.pool.conn.rollback = failed_cleanup
        self.pool.conn.close = failed_cleanup
        self.facade.failure = RuntimeError('private details')
        response = self.client.get('/v1/items', headers=self.headers)
        self.assertEqual(response.status_code, 500)
        count = len(self.pool.events)
        self.facade.failure = None
        response = self.client.get('/v1/items', headers=self.headers)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(len(self.pool.events), count)

    def test_release_failure_after_commit_blocks_pool_and_returns_503(self):
        @asynccontextmanager
        async def failed_release():
            yield self.pool.conn
            raise RuntimeError('release failure')
        self.pool.connection = failed_release
        response = self.client.get('/v1/items', headers=self.headers)
        self.assertEqual((response.status_code, response.json()['code']), (503, 'unavailable'))
        self.assertNotIn('release failure', response.text)
        self.assertIn('commit', [event[0] for event in self.pool.events])
        self.assertEqual(self.client.get('/v1/items', headers=self.headers).status_code, 503)

    def test_api_error_on_release_after_commit_blocks_pool_and_returns_503(self):
        @asynccontextmanager
        async def failed_release():
            yield self.pool.conn
            raise APIError(409, 'conflict', 'release failed')
        self.pool.connection = failed_release
        response = self.client.get('/v1/items', headers=self.headers)
        self.assertEqual((response.status_code, response.json()['code']), (503, 'unavailable'))
        self.assertNotIn('release failed', response.text)
        self.assertIn('commit', [event[0] for event in self.pool.events])
        self.assertFalse(self.client.app.state.adapter_pool_state.usable)
        count = len(self.pool.events)
        self.assertEqual(self.client.get('/v1/items', headers=self.headers).status_code, 503)
        self.assertEqual(len(self.pool.events), count)

    def test_release_failure_preserves_cancellation_and_blocks_pool(self):
        from app import Principal
        @asynccontextmanager
        async def failed_release():
            try:
                yield self.pool.conn
            finally:
                raise RuntimeError('release failure')
        self.pool.connection = failed_release
        self.facade.failure = asyncio.CancelledError()
        async def run():
            from adapter_pool import PoolState
            state = PoolState(self.pool)
            gateway = TransactionGateway(self.pool, self.facade, 'request', state)
            user = Principal('alice', 'workspace-a', frozenset({'read'}))
            with self.assertRaises(asyncio.CancelledError):
                await gateway.get_item(user, 'x')
            self.assertFalse(state.usable)
            self.assertIn(('close', None), self.pool.events)
        asyncio.run(run())

    def test_pool_suppression_cannot_turn_failure_into_success(self):
        @asynccontextmanager
        async def suppress_error():
            try:
                yield self.pool.conn
            except RuntimeError:
                pass
        self.pool.connection = suppress_error
        self.facade.failure = RuntimeError('secret')
        self.assertEqual(self.client.get('/v1/items', headers=self.headers).status_code, 500)
        self.facade.failure = None
        self.assertEqual(self.client.get('/v1/items', headers=self.headers).status_code, 503)

    def test_production_refused(self):
        with patch.dict('os.environ', {'APP_ENV': 'production'}):
            with self.assertRaises(RuntimeError):
                create_adapter_app(pool_factory=Pool, facade=self.facade)

    def test_cleanup_failure_preserves_original_error(self):
        from app import Principal
        async def failed_rollback():
            raise RuntimeError('rollback failed')
        async def failed_close():
            raise RuntimeError('close failed')
        self.pool.conn.rollback = failed_rollback
        self.pool.conn.close = failed_close
        self.facade.failure = asyncio.CancelledError()
        async def run():
            with self.assertRaises(asyncio.CancelledError):
                await TransactionGateway(self.pool, self.facade, 'request').get_item(
                    Principal('alice', 'workspace-a', frozenset({'read'})), 'x')
        asyncio.run(run())

    def test_cancellation_during_commit_discards(self):
        from app import Principal
        async def cancelled_commit():
            raise asyncio.CancelledError()
        old_conn = self.pool.conn
        self.pool.conn.commit = cancelled_commit
        async def run():
            with self.assertRaises(asyncio.CancelledError):
                await TransactionGateway(self.pool, self.facade, 'request').get_item(
                    Principal('alice', 'workspace-a', frozenset({'read'})), 'missing')
        # Use a successful facade so cancellation happens at commit.
        async def success(*args):
            return None
        self.facade.invoke = success
        asyncio.run(run())
        self.assertTrue(old_conn.closed)
        self.assertIsNot(old_conn, self.pool.conn)
        self.assertNotIn('rollback', [event[0] for event in self.pool.events])

    def test_allowlisted_constraint_only(self):
        exc = RuntimeError('secret')
        exc.sqlstate, exc.diag = '23505', SimpleNamespace(constraint_name='item_idempotency_intent_key')
        self.assertEqual(map_error(exc).status, 409)
        exc.diag.constraint_name = 'private_constraint'
        self.assertEqual(map_error(exc).status, 500)

    def test_cancellation_rolls_back(self):
        from app import Principal
        self.facade.failure = asyncio.CancelledError()
        async def run():
            with self.assertRaises(asyncio.CancelledError):
                await TransactionGateway(self.pool, self.facade, 'request').get_item(
                    Principal('alice', 'workspace-a', frozenset({'read'})), 'x')
        asyncio.run(run())
        self.assertEqual(self.pool.events[-1][0], 'rollback')
        self.assertIsNone(self.pool.conn.context)


if __name__ == '__main__':
    unittest.main()
