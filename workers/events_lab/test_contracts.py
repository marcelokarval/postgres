import unittest
from datetime import datetime, timedelta, timezone

from contracts import (CapabilityUnavailable, Cursor, Deliveries, Envelope, PgmqProbeResult,
                       Quarantine, Registry, ResyncRequired, consume_offline, require_pgmq)
from doubles import FakeProvider, FakeQueue, Job, OfflineWorker, Workflow, fail_to_dlq, reconcile_before_retry

NOW = datetime(2025, 1, 1, tzinfo=timezone.utc)


def event(event_id='a', version=1):
    return Envelope(version, event_id, 'lead.changed', NOW, 'tenant', 'corr', 'lead/1')


class ContractsTest(unittest.TestCase):
    def test_registry_known_unknown_and_invalid(self):
        registry = Registry()
        registry.register('lead.changed', 1, lambda p: event(p['id']))
        registry.register('lead.changed', 2, lambda p: event(p['id'], 2))
        self.assertEqual(registry.decode({'kind': 'lead.changed', 'version': 2, 'id': 'x'}).event_id, 'x')
        for version in (3, True, 1.0):
            with self.assertRaises(Quarantine):
                registry.decode({'kind': 'lead.changed', 'version': version, 'id': 'x'})
        with self.assertRaises(ValueError):
            registry.register('other', True, lambda p: p)
        with self.assertRaises(Quarantine):
            registry.decode({'kind': 'lead.changed', 'version': 1, 'id': ''})
        with self.assertRaises(ValueError):
            registry.register('lead.changed', 1, lambda p: p)
        registry.register('badversion', 1, lambda p: Envelope(True, 'x', 'badversion', NOW, 'tenant', 'c', 'r'))
        with self.assertRaises(Quarantine):
            registry.decode({'kind': 'badversion', 'version': 1})
        registry.register('bad', 1, lambda p: Envelope(1, 'x', 'bad', NOW, '', 'c', 'r'))
        with self.assertRaises(Quarantine):
            registry.decode({'kind': 'bad', 'version': 1})

    def test_envelope_adapters_validate_identity_fields_and_time(self):
        registry = Registry()
        registry.register('lead.changed', 1, lambda p: event(p['id']))
        registry.register('lead.changed', 2, lambda p: event(p['id'], 2))
        for version in (1, 2):
            self.assertEqual(registry.decode({'kind': 'lead.changed', 'version': version, 'id': 'x'}),
                             event('x', version))
        for bad in (None, [], {}, {'kind': [], 'version': 1},
                    {'kind': ' lead.changed', 'version': 1},
                    {'kind': 'lead.changed', 'version': 1}):
            with self.subTest(payload=bad), self.assertRaises(Quarantine):
                registry.decode(bad)
        for name, adapted in (
            ('identity', Envelope(2, 'x', 'identity', NOW, 't', 'c', 'r')),
            ('tenant', Envelope(1, 'x', 'tenant', NOW, ' ', 'c', 'r')),
            ('correlation', Envelope(1, 'x', 'correlation', NOW, 't', '', 'r')),
            ('reference', Envelope(1, 'x', 'reference', NOW, 't', 'c', '')),
            ('timestamp', Envelope(1, 'x', 'timestamp', NOW.replace(tzinfo=None), 't', 'c', 'r')),
        ):
            registry.register(name, 1, lambda p, value=adapted: value)
            with self.subTest(name=name), self.assertRaises(Quarantine):
                registry.decode({'kind': name, 'version': 1})
        with self.assertRaises(ValueError):
            registry.register(' lead.changed ', 1, lambda p: p)

    def test_pgmq_gate_and_quarantine_prevent_effects_offline(self):
        registry = Registry()
        registry.register('lead.changed', 1, lambda p: event(p['id']))
        registry.register('lead.changed', 2, lambda p: event(p['id'], 2))
        effects = []
        healthy = lambda: PgmqProbeResult('1.5.0', True)
        for version in (1, 2):
            consume_offline({'kind': 'lead.changed', 'version': version, 'id': 'x'},
                            registry, healthy, '1.5.0', effects.append)
        self.assertEqual(effects, [event('x'), event('x', 2)])
        def broken():
            raise RuntimeError('unavailable')
        for probe in (broken, lambda: None, lambda: PgmqProbeResult('1.4.0', True),
                      lambda: PgmqProbeResult('1.5.0', False),
                      lambda: PgmqProbeResult('1.5.0', 1)):
            with self.subTest(probe=probe), self.assertRaises(CapabilityUnavailable):
                consume_offline({'kind': 'lead.changed', 'version': 1, 'id': 'x'},
                                registry, probe, '1.5.0', effects.append)
        with self.assertRaises(CapabilityUnavailable):
            require_pgmq(healthy, '')
        with self.assertRaises(Quarantine):
            consume_offline({'kind': 'lead.changed', 'version': 3, 'id': 'x'},
                            registry, healthy, '1.5.0', effects.append)
        self.assertEqual(effects, [event('x'), event('x', 2)])

    def test_out_of_order_ack_scope_and_expiry(self):
        store = Deliveries()
        store.publish(event('b'), ['one', 'two'])
        store.publish(event('a'), ['one', 'two'])
        store.checkpoints.add(('one', 'opaque'))
        cursor = Cursor(1, 'one', 'opaque', NOW + timedelta(hours=1))
        permit = lambda dest, tenant, kind: tenant == 'tenant'
        self.assertEqual({e.event_id for e in store.catch_up('one', cursor, NOW, permit)}, {'a', 'b'})
        self.assertEqual(store.catch_up('one', cursor, NOW, lambda *args: False), [])
        store.ack('one', 'a', NOW, lambda *args: True)
        self.assertEqual(store.ack('one', 'a', NOW + timedelta(seconds=1), lambda *args: True), NOW)
        self.assertIn(('two', 'a'), store.pending)
        with self.assertRaises(PermissionError):
            store.ack('two', 'a', NOW, lambda *args: False)
        with self.assertRaises(ValueError):
            store.publish(event('a'), ['one', 'two', 'new'])
        for invalid in (42, Cursor(True, 'one', 'opaque', NOW + timedelta(hours=1)), Cursor(1, 'one', 'opaque', NOW), Cursor(1, 'one', 'unknown', NOW + timedelta(hours=1))):
            with self.assertRaises(ResyncRequired):
                store.catch_up('one', invalid, NOW, permit)

    def test_lease_dlq_and_reconciliation(self):
        queue = FakeQueue()
        first = queue.read('m', 'first', 0, 10)
        with self.assertRaises(ValueError):
            queue.read('m', 'second', 5, 20)
        second = queue.read('m', 'second', 10, 20)
        with self.assertRaises(ValueError):
            queue.archive(first, 11)
        queue.set_vt(second, 11, 30)
        fail_to_dlq(queue, second, 12, 'permanent')
        self.assertEqual(queue.dlq, [('m', 'permanent')])
        self.assertEqual(queue.archived, ['m'])
        with self.assertRaises(ValueError):
            queue.read('m', 'second', 13, 30)
        with self.assertRaises(ValueError):
            fail_to_dlq(queue, first, 13, 'error')
        provider = FakeProvider({'key': 'succeeded'})
        self.assertEqual(reconcile_before_retry(provider, 'key'), 'succeeded')
        self.assertEqual(reconcile_before_retry(provider, 'uncertain'), 'review')
        self.assertEqual(provider.calls, [])
        provider.results['key2'] = 'absent'
        self.assertEqual(reconcile_before_retry(provider, 'key2'), 'sent')
        self.assertEqual(provider.calls, ['key2'])

    def test_offline_worker_retry_redrive_and_fencing(self):
        clock = [0]
        queue = FakeQueue()
        worker = OfflineWorker(queue, 'w1', lambda: clock[0], lambda: 0.5, lease_seconds=10, base=4, cap=5)
        job = Job('m', 'tenant', 'stable-key', 2)
        with self.assertRaises(ValueError):
            worker.reserve(job, 'other')
        lease = worker.reserve(job, 'tenant')
        clock[0] = 3
        lease = worker.renew(job, lease)
        worker.finish(job, lease, 'transient')
        self.assertEqual(job.next_at, 5)
        with self.assertRaises(ValueError):
            lease = worker.reserve(job, 'tenant')
        clock[0] = 5
        lease = worker.reserve(job, 'tenant')
        worker.finish(job, lease, 'transient')
        self.assertEqual(job.state, 'failed')
        self.assertEqual(queue.dlq[-1], ('m', 'transient'))
        with self.assertRaises(ValueError):
            worker.redrive(job, False, 'operator', 'r1')
        worker.redrive(job, True, 'operator', 'r1')
        self.assertEqual(job.redrives, [(1, 'operator', 'stable-key')])
        lease = worker.reserve(job, 'tenant')
        clock[0] = 20
        with self.assertRaises(ValueError):
            worker.finish(job, lease, 'succeeded')
        self.assertEqual(job.state, 'in_progress')

    def test_invalid_input_jitter_and_uncertain_effect(self):
        queue = FakeQueue()
        worker = OfflineWorker(queue, 'worker', lambda: 0, lambda: 2)
        with self.assertRaises(ValueError):
            worker.reserve(Job('', 'tenant', 'key', 2), 'tenant')
        job = Job('message', 'tenant', 'key', 2)
        lease = worker.reserve(job, 'tenant')
        with self.assertRaises(ValueError):
            worker.finish(job, lease, 'transient')
        self.assertEqual(job.state, 'in_progress')
        worker.finish(job, lease, 'unknown')
        self.assertEqual(job.state, 'reconciling')
        with self.assertRaises(ValueError):
            worker.redrive(job, True, 'unknown outcome', 'r2')

    def test_same_owner_reacquisition_fences_old_attempt_and_redrive(self):
        clock = [0]
        queue = FakeQueue()
        first = OfflineWorker(queue, 'same', lambda: clock[0], lambda: 0)
        second = OfflineWorker(queue, 'same', lambda: clock[0], lambda: 0)
        job = Job('m', 'tenant', 'effect', 3)
        stale = first.reserve(job, 'tenant')
        first.finish(job, stale, 'transient')
        current = second.reserve(job, 'tenant')
        self.assertNotEqual(stale.token, current.token)
        for action in (lambda: first.renew(job, stale),
                       lambda: first.finish(job, stale, 'succeeded'),
                       lambda: first.finish(job, stale, 'permanent')):
            with self.assertRaises(ValueError):
                action()
        self.assertEqual((job.state, job.attempts, queue.dlq), ('in_progress', 2, []))
        second.finish(job, current, 'permanent')
        second.redrive(job, True, 'reviewed', 'request')
        new = second.reserve(job, 'tenant')
        with self.assertRaises(ValueError):
            first.finish(job, stale, 'succeeded')
        second.finish(job, new, 'succeeded')
        self.assertEqual(job.state, 'succeeded')

    def test_expiry_requires_reconciliation_before_retry(self):
        clock = [0]
        queue = FakeQueue()
        worker = OfflineWorker(queue, 'w', lambda: clock[0], lambda: 0, lease_seconds=10)
        job = Job('m', 'tenant', 'effect', 2)
        old = worker.reserve(job, 'tenant')
        clock[0] = 10
        for action in (lambda: worker.renew(job, old),
                       lambda: worker.finish(job, old, 'succeeded'),
                       lambda: worker.reserve(job, 'tenant')):
            with self.assertRaises(ValueError):
                action()
        worker.recover_expired(job, old)
        worker.reconcile(job, 'unknown')
        with self.assertRaises(ValueError):
            worker.reserve(job, 'tenant')
        worker.reconcile(job, 'absent')
        current = worker.reserve(job, 'tenant')
        with self.assertRaises(ValueError):
            worker.finish(job, old, 'succeeded')
        worker.finish(job, current, 'succeeded')
        self.assertEqual(job.attempts, 2)

    def test_redrive_request_replay_is_idempotent_and_authorized(self):
        queue = FakeQueue()
        worker = OfflineWorker(queue, 'w', lambda: 0, lambda: 0)
        job = Job('m', 'tenant', 'effect', 1)
        lease = worker.reserve(job, 'tenant')
        worker.finish(job, lease, 'permanent')
        self.assertEqual(worker.redrive(job, True, 'operator', 'r1'), 1)
        self.assertEqual(worker.redrive(job, True, 'operator', 'r1'), 1)
        self.assertEqual((job.message, job.redrives), ('m/redrive/1', [(1, 'operator', 'effect')]))
        for authorized, reason, request in ((False, 'operator', 'r1'),
                                             (True, 'changed', 'r1'),
                                             (True, 'operator', 'r2')):
            with self.assertRaises(ValueError):
                worker.redrive(job, authorized, reason, request)
        lease = worker.reserve(job, 'tenant')
        worker.finish(job, lease, 'succeeded')
        self.assertEqual(worker.redrive(job, True, 'operator', 'r1'), 1)
        with self.assertRaises(ValueError):
            worker.redrive(job, True, 'operator', 'r2')

    def test_dlq_write_failure_and_archive_retry(self):
        class BrokenList(list):
            def append(self, value):
                raise RuntimeError('storage unavailable')
        queue = FakeQueue(dlq=BrokenList())
        lease = queue.read('m', 'w', 0, 10)
        with self.assertRaises(RuntimeError):
            fail_to_dlq(queue, lease, 1, 'permanent')
        self.assertEqual(queue.archived, [])
        self.assertIn('m', queue.leases)
        queue.dlq = []
        archive = queue.archive
        queue.archive = lambda *args: (_ for _ in ()).throw(RuntimeError('archive failed'))
        with self.assertRaises(RuntimeError):
            fail_to_dlq(queue, lease, 1, 'permanent')
        queue.archive = archive
        fail_to_dlq(queue, lease, 2, 'permanent')
        self.assertEqual(queue.dlq, [('m', 'permanent')])
        self.assertEqual(queue.archived, ['m'])

    def test_retry_does_not_repeat_unconfirmed_effect(self):
        provider = FakeProvider({'key': 'absent'})
        self.assertEqual(reconcile_before_retry(provider, 'key'), 'sent')
        self.assertEqual(reconcile_before_retry(provider, 'key'), 'review')
        self.assertEqual(provider.calls, ['key'])
        provider.results['key'] = 'succeeded'
        self.assertEqual(reconcile_before_retry(provider, 'key'), 'succeeded')
        self.assertEqual(provider.calls, ['key'])

    def test_workflow_acceptance_and_duplicate_callback(self):
        workflow = Workflow('c', 1)
        workflow.accepted('exec')
        self.assertEqual(workflow.state, 'waiting_external')
        self.assertFalse(workflow.callback(False, 'c', 1, 'exec', 'succeeded'))
        self.assertFalse(workflow.callback(True, 'c', 0, 'exec', 'succeeded'))
        self.assertFalse(workflow.callback(True, 'wrong', 1, 'exec', 'succeeded'))
        self.assertFalse(workflow.callback(True, 'c', 1, 'wrong', 'succeeded'))
        self.assertTrue(workflow.callback(True, 'c', 1, 'exec', 'succeeded'))
        self.assertFalse(workflow.callback(True, 'c', 1, 'exec', 'failed'))
        self.assertEqual((workflow.state, workflow.terminal_events), ('succeeded', 1))
        missing = Workflow('c', 1)
        missing.accepted(None)
        self.assertEqual(missing.state, 'reconciling')
        self.assertFalse(missing.callback(True, 'c', 1, None, 'succeeded'))


if __name__ == '__main__':
    unittest.main()
