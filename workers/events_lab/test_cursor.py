import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from contracts import Cursor, CursorProtocol, Deliveries, Envelope, ResyncRequired

NOW = datetime(2025, 1, 1, tzinfo=timezone.utc)


def event(identifier):
    return Envelope(1, identifier, 'lead.changed', NOW, 'tenant', 'corr', 'lead/1')


class CursorProtocolTest(unittest.TestCase):
    def setUp(self):
        self.store = Deliveries()
        self.protocol = CursorProtocol(self.store)
        self.cursor = self.protocol.resync('one', 'checkpoint', NOW, NOW + timedelta(hours=1),
                                           lambda _: True, lambda *_: True)
        self.permit = lambda *_: True

    def test_late_smaller_id_and_destination_ack(self):
        self.store.publish(event('b'), ['one', 'two'])
        self.protocol.ack('one', 'b', NOW, self.permit)
        self.store.publish(event('a'), ['one', 'two'])
        self.assertEqual(self.protocol.catch_up('one', self.cursor, NOW, self.permit), [event('a')])
        self.assertEqual(self.protocol.ack('one', 'b', NOW + timedelta(seconds=1), self.permit), NOW)
        with self.assertRaises(PermissionError):
            self.protocol.ack('one', 'a', NOW, lambda *_: False)
        with self.assertRaises(PermissionError):
            self.protocol.ack('three', 'a', NOW, self.permit)
        self.assertEqual(set(self.store.pending), {('one', 'a'), ('two', 'a'), ('two', 'b')})
        self.assertEqual(self.protocol.catch_up('one', self.cursor, NOW, lambda *_: 1), [])
        with self.assertRaises(PermissionError):
            self.protocol.ack('one', 'b', NOW, lambda *_: 1)

    def test_invalid_expired_tampered_or_wrong_scope_require_resync(self):
        invalid = [42, None, replace(self.cursor, version=True), replace(self.cursor, version=1),
                   replace(self.cursor, destination='two'), replace(self.cursor, checkpoint='unknown'),
                   replace(self.cursor, checkpoint=[]), replace(self.cursor, expires_at=None),
                   replace(self.cursor, expires_at=NOW.replace(tzinfo=None)),
                   replace(self.cursor, expires_at=NOW + timedelta(days=1))]
        for cursor in invalid:
            with self.subTest(cursor=cursor), self.assertRaises(ResyncRequired):
                self.protocol.catch_up('one', cursor, NOW, self.permit)
        with self.assertRaises(ResyncRequired):
            self.protocol.catch_up('one', self.cursor, self.cursor.expires_at, self.permit)
        with self.assertRaises(ResyncRequired):
            self.protocol.catch_up('one', self.cursor, None, self.permit)

    def test_resync_failure_never_issues_cursor(self):
        for authorized, snapshot, error in ((lambda _: False, self.permit, PermissionError),
                                             (lambda _: True, lambda *_: False, ResyncRequired)):
            with self.assertRaises(error):
                self.protocol.resync('two', 'new', NOW, NOW + timedelta(hours=1), authorized, snapshot)
        self.assertNotIn(('two', 'new'), self.protocol.issued)
        def broken(*_):
            raise RuntimeError('snapshot failed')
        with self.assertRaises(RuntimeError):
            self.protocol.resync('two', 'new', NOW, NOW + timedelta(hours=1), self.permit, broken)
        self.assertNotIn(('two', 'new'), self.protocol.issued)
        with self.assertRaises(ValueError):
            self.protocol.resync('one', 'checkpoint', NOW, NOW + timedelta(hours=2), self.permit, self.permit)

    def test_invalid_inputs_do_not_mutate_state(self):
        for bad, destinations in ((event(''), ['one']), (event('x'), 'one'),
                                  (event('x'), ['one', None]), (event('x'), [])):
            with self.assertRaises(ValueError):
                self.store.publish(bad, destinations)
        self.assertEqual((self.store.events, self.store.pending), ({}, {}))
        self.store.publish(event('x'), ['one'])
        for now in (None, NOW.replace(tzinfo=None)):
            with self.assertRaises(ValueError):
                self.protocol.ack('one', 'x', now, self.permit)
        self.assertIn(('one', 'x'), self.store.pending)


if __name__ == '__main__':
    unittest.main()
