"""Additional offline worker boundary and failure tests."""
import math
import unittest

try:
    from .doubles import FakeQueue, Job, OfflineWorker
except ImportError:
    from doubles import FakeQueue, Job, OfflineWorker


class WorkerBoundaries(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.queue = FakeQueue()
        self.worker = OfflineWorker(self.queue, 'w', lambda: self.now, lambda: 1,
                                    lease_seconds=10, base=4, cap=5)
        self.job = Job('m', 'tenant-a', 'effect', 2)

    def test_tenant_checked_before_redrive_replay_and_mutation(self):
        lease = self.worker.reserve(self.job, 'tenant-a')
        self.worker.finish(self.job, lease, 'permanent')
        with self.assertRaises(ValueError):
            self.worker.redrive(self.job, True, 'reviewed', 'r', tenant='tenant-b')
        self.assertEqual((self.job.generation, self.job.state), (0, 'failed'))
        self.assertEqual(self.worker.redrive(self.job, True, 'reviewed', 'r', tenant='tenant-a'), 1)
        with self.assertRaises(ValueError):
            self.worker.redrive(self.job, True, 'reviewed', 'r', tenant='tenant-b')
        self.assertEqual(self.worker.redrive(self.job, True, 'reviewed', 'r', tenant='tenant-a'), 1)
        with self.assertRaises(ValueError):
            self.worker.redrive(self.job, True, 'changed', 'r', tenant='tenant-a')
        self.assertEqual(self.job.effect_key, 'effect')

    def test_expiry_after_renewal_and_lost_owner(self):
        lease = self.worker.reserve(self.job, 'tenant-a')
        self.now = 5
        renewed = self.worker.renew(self.job, lease)
        self.now = 10
        with self.assertRaises(ValueError):
            self.worker.recover_expired(self.job, renewed)
        self.now = 15
        other = OfflineWorker(self.queue, 'other', lambda: self.now, lambda: 0)
        with self.assertRaises(ValueError):
            other.recover_expired(self.job, renewed)
        self.worker.recover_expired(self.job, renewed)
        self.worker.reconcile(self.job, 'unknown')
        self.assertEqual(self.job.state, 'reconciling')
        self.worker.reconcile(self.job, 'absent')
        self.assertEqual(self.worker.reserve(self.job, 'tenant-a').token, 2)

    def test_full_jitter_cap_and_nonfinite_jitter(self):
        lease = self.worker.reserve(self.job, 'tenant-a')
        self.worker.jitter = lambda: math.nan
        with self.assertRaises(ValueError):
            self.worker.finish(self.job, lease, 'transient')
        self.assertEqual((self.job.state, self.job.attempts), ('in_progress', 1))
        self.worker.jitter = lambda: 1
        self.worker.finish(self.job, lease, 'transient')
        self.assertEqual(self.job.next_at, 4)
        self.now = 4
        lease = self.worker.reserve(self.job, 'tenant-a')
        self.worker.finish(self.job, lease, 'transient')
        self.assertEqual(self.job.state, 'failed')
        self.assertEqual(self.queue.dlq, [('m', 'transient')])

    def test_large_exponent_and_real_retry_cap(self):
        queue = FakeQueue()
        worker = OfflineWorker(queue, 'w', lambda: 0, lambda: 1,
                               base=1e-300, cap=1e300)
        job = Job('m', 't', 'effect', 1102, attempts=1100)
        lease = worker.reserve(job, 't')
        worker.finish(job, lease, 'transient')
        self.assertEqual(job.state, 'retry_wait')
        self.assertTrue(math.isfinite(job.next_at))
        self.assertAlmostEqual(job.next_at, math.ldexp(1e-300, 1100))

        queue = FakeQueue()
        worker = OfflineWorker(queue, 'w', lambda: 0, lambda: 1, base=4, cap=5)
        job = Job('m', 't', 'effect', 4, attempts=1)
        lease = worker.reserve(job, 't')
        worker.finish(job, lease, 'transient')
        self.assertEqual((job.state, job.next_at), ('retry_wait', 5))

    def test_nonfinite_configuration_and_invalid_attempts(self):
        for value in (math.inf, math.nan, 0, -1):
            with self.assertRaises(ValueError):
                OfflineWorker(self.queue, 'w', lambda: 0, lambda: 0, cap=value)
        for value in (0, True, 1.5):
            self.job.max_attempts = value
            with self.assertRaises(ValueError):
                self.worker.reserve(self.job, 'tenant-a')
        self.assertEqual(self.queue.leases, {})

    def test_dlq_failure_keeps_attempt_and_lease(self):
        class Broken(list):
            def append(self, value):
                raise RuntimeError('unavailable')
        self.queue.dlq = Broken()
        lease = self.worker.reserve(self.job, 'tenant-a')
        with self.assertRaises(RuntimeError):
            self.worker.finish(self.job, lease, 'permanent')
        self.assertEqual(self.job.state, 'in_progress')
        self.assertEqual(self.queue.leases['m'], lease)
        self.assertEqual(self.queue.archived, [])
        self.queue.dlq = []
        self.worker.finish(self.job, lease, 'permanent')
        self.assertEqual(self.job.state, 'failed')

class ClockBoundaries(unittest.TestCase):
    def test_nonfinite_clock_never_changes_lease_or_job(self):
        for invalid in (float('nan'), float('inf'), -float('inf')):
            for operation in ('archive', 'renew', 'finish', 'recover'):
                queue = FakeQueue()
                clock = [0]
                worker = OfflineWorker(queue, 'w', lambda: clock[0], lambda: 0)
                job = Job('m', 't', 'effect', 2)
                lease = worker.reserve(job, 't')
                clock[0] = invalid
                actions = {'archive': lambda: queue.archive(lease, invalid),
                           'renew': lambda: worker.renew(job, lease),
                           'finish': lambda: worker.finish(job, lease, 'unknown'),
                           'recover': lambda: worker.recover_expired(job, lease)}
                with self.subTest(invalid=invalid, operation=operation), self.assertRaises(ValueError):
                    actions[operation]()
                self.assertEqual((job.state, job.attempts, queue.archived), ('in_progress', 1, []))
                self.assertEqual(queue.leases['m'], lease)
            job.state = 'reconciling'
            with self.assertRaises(ValueError):
                worker.reconcile(job, 'absent')
            self.assertEqual(job.state, 'reconciling')

    def test_retry_overflow_and_boolean_jitter_preserve_lease(self):
        for jitter, now in ((True, 0), (1, 1e308)):
            queue = FakeQueue()
            clock = [0]
            worker = OfflineWorker(queue, 'w', lambda: clock[0], lambda: jitter,
                                   lease_seconds=1e308, base=1e308, cap=1e308)
            job = Job('m', 't', 'effect', 2)
            lease = worker.reserve(job, 't')
            # For overflow, retain a valid lease at a time with a finite deadline.
            if now:
                queue.leases['m'] = type(lease)('m', 'w', lease.token, 1.7e308)
            clock[0] = now
            with self.assertRaises(ValueError):
                worker.finish(job, lease, 'transient')
            self.assertEqual(job.state, 'in_progress')
            self.assertIn('m', queue.leases)

    def test_one_clock_read_per_transition(self):
        calls = []
        def clock():
            calls.append(0)
            return 0 if len(calls) == 1 else float('nan')
        queue = FakeQueue()
        worker = OfflineWorker(queue, 'w', clock, lambda: 0)
        job = Job('m', 't', 'effect', 2)
        lease = worker.reserve(job, 't')
        calls.clear()
        worker.renew(job, lease)
        self.assertEqual(len(calls), 1)
        calls.clear()
        worker.finish(job, lease, 'unknown')
        self.assertEqual(len(calls), 1)


if __name__ == '__main__':
    unittest.main()
