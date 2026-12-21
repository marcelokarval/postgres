import unittest
from datetime import datetime, timedelta, timezone

from contracts import Cursor, Deliveries, Envelope, Quarantine, Registry, ResyncRequired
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
        queue.read('m', 'first', 0, 10)
        with self.assertRaises(ValueError):
            queue.read('m', 'second', 5, 20)
        queue.read('m', 'second', 10, 20)
        with self.assertRaises(ValueError):
            queue.archive('m', 'first', 11)
        queue.set_vt('m', 'second', 11, 30)
        fail_to_dlq(queue, 'm', 'second', 12, 'permanent')
        self.assertEqual(queue.dlq, [('m', 'permanent')])
        self.assertEqual(queue.archived, ['m'])
        with self.assertRaises(ValueError):
            queue.read('m', 'second', 13, 30)
        with self.assertRaises(ValueError):
            fail_to_dlq(queue, 'missing', None, 13, 'error')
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
        worker.reserve(job, 'tenant')
        clock[0] = 3
        worker.renew(job)
        worker.finish(job, 'transient')
        self.assertEqual(job.next_at, 5)
        with self.assertRaises(ValueError):
            worker.reserve(job, 'tenant')
        clock[0] = 5
        worker.reserve(job, 'tenant')
        worker.finish(job, 'transient')
        self.assertEqual(job.state, 'failed')
        self.assertEqual(queue.dlq[-1], ('m', 'transient'))
        with self.assertRaises(ValueError):
            worker.redrive(job, False, 'operator')
        worker.redrive(job, True, 'operator')
        self.assertEqual(job.redrives, [(1, 'operator', 'stable-key')])
        worker.reserve(job, 'tenant')
        clock[0] = 20
        with self.assertRaises(ValueError):
            worker.finish(job, 'succeeded')
        self.assertEqual(job.state, 'in_progress')

    def test_invalid_input_jitter_and_uncertain_effect(self):
        queue = FakeQueue()
        worker = OfflineWorker(queue, 'worker', lambda: 0, lambda: 2)
        with self.assertRaises(ValueError):
            worker.reserve(Job('', 'tenant', 'key', 2), 'tenant')
        job = Job('message', 'tenant', 'key', 2)
        worker.reserve(job, 'tenant')
        with self.assertRaises(ValueError):
            worker.finish(job, 'transient')
        self.assertEqual(job.state, 'in_progress')
        worker.finish(job, 'unknown')
        self.assertEqual(job.state, 'reconciling')
        with self.assertRaises(ValueError):
            worker.redrive(job, True, 'unknown outcome')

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
