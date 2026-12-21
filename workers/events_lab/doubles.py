"""Offline doubles: no transport, scheduling, credentials or external effects."""
from dataclasses import dataclass, field


@dataclass
class FakeQueue:
    archived: list = field(default_factory=list)
    dlq: list = field(default_factory=list)
    leases: dict = field(default_factory=dict)

    def read(self, message, owner, now, until):
        current = self.leases.get(message)
        if message in self.archived or until <= now or (current is not None and current[1] > now):
            raise ValueError('message reserved or invalid lease')
        self.leases[message] = (owner, until)

    def set_vt(self, message, owner, now, until):
        current = self.leases.get(message)
        if current is None or current[0] != owner or current[1] <= now or until <= now:
            raise ValueError('lease lost')
        self.leases[message] = (owner, until)

    def archive(self, message, owner, now):
        current = self.leases.get(message)
        if current is None or current[0] != owner or current[1] <= now:
            raise ValueError('lease lost')
        self.archived.append(message)
        del self.leases[message]


@dataclass
class FakeProvider:
    results: dict = field(default_factory=dict)
    calls: list = field(default_factory=list)

    def lookup(self, key):
        return self.results.get(key, 'unknown')

    def send(self, key):
        self.calls.append(key)


def reconcile_before_retry(provider, key):
    """Only a proven absence permits a retry; uncertainty requires review."""
    result = provider.lookup(key)
    if result == 'absent':
        provider.send(key)
        return 'sent'
    return {'succeeded': 'succeeded', 'unknown': 'review'}.get(result, 'review')


def fail_to_dlq(queue, message, owner, now, diagnostic):
    if not diagnostic:
        raise ValueError('diagnostic required')
    lease = queue.leases.get(message)
    if lease is None or lease[0] != owner or lease[1] <= now:
        raise ValueError('lease lost')
    queue.dlq.append((message, diagnostic))
    queue.archive(message, owner, now)


@dataclass
class Workflow:
    correlation: str
    generation: int
    state: str = 'pending'
    execution_id: str | None = None
    terminal_events: int = 0
    discards: list = field(default_factory=list)

    def accepted(self, execution_id):
        if self.state != 'pending':
            raise ValueError('invalid state')
        self.execution_id = execution_id
        self.state = 'waiting_external' if execution_id else 'reconciling'

    def callback(self, authenticated, correlation, generation, execution_id, outcome):
        if not authenticated or correlation != self.correlation or generation != self.generation or not self.execution_id or execution_id != self.execution_id or self.state not in ('waiting_external', 'reconciling') or outcome not in ('succeeded', 'failed'):
            self.discards.append('invalid_or_stale')
            return False
        self.state = outcome
        self.terminal_events += 1
        return True


@dataclass
class Job:
    message: str
    tenant: str
    effect_key: str
    max_attempts: int
    state: str = 'ready'
    attempts: int = 0
    generation: int = 0
    next_at: float = 0
    redrives: list = field(default_factory=list)


class OfflineWorker:
    """Deterministic reference model; caller supplies clock and jitter fraction."""
    def __init__(self, queue, owner, clock, jitter, lease_seconds=30, base=2, cap=60):
        if not owner or lease_seconds <= 0 or base <= 0 or cap <= 0:
            raise ValueError('invalid worker configuration')
        self.queue, self.owner, self.clock, self.jitter = queue, owner, clock, jitter
        self.lease_seconds, self.base, self.cap = lease_seconds, base, cap

    def reserve(self, job, tenant):
        now = self.clock()
        if not job.message or not job.effect_key or not job.tenant or tenant != job.tenant or job.max_attempts < 1:
            raise ValueError('invalid job or tenant')
        if job.state not in ('ready', 'retry_wait') or now < job.next_at or job.attempts >= job.max_attempts:
            raise ValueError('job not eligible')
        self.queue.read(job.message, self.owner, now, now + self.lease_seconds)
        job.attempts += 1
        job.state = 'in_progress'

    def renew(self, job):
        now = self.clock()
        if job.state != 'in_progress':
            raise ValueError('job not in progress')
        self.queue.set_vt(job.message, self.owner, now, now + self.lease_seconds)

    def finish(self, job, result):
        now = self.clock()
        if job.state != 'in_progress':
            raise ValueError('job not in progress')
        lease = self.queue.leases.get(job.message)
        if lease is None or lease[0] != self.owner or lease[1] <= now:
            raise ValueError('lease lost')
        if result == 'succeeded':
            self.queue.archive(job.message, self.owner, now)
            job.state = 'succeeded'
        elif result == 'unknown':
            job.state = 'reconciling'
        elif result == 'permanent' or (result == 'transient' and job.attempts >= job.max_attempts):
            fail_to_dlq(self.queue, job.message, self.owner, now, result)
            job.state = 'failed'
        elif result == 'transient':
            fraction = self.jitter()
            if not 0 <= fraction <= 1:
                raise ValueError('jitter out of range')
            delay = min(self.cap, self.base * (2 ** (job.attempts - 1)))
            job.next_at = now + delay * fraction
            job.state = 'retry_wait'
            del self.queue.leases[job.message]
        else:
            raise ValueError('invalid result')

    def redrive(self, job, authorized, reason):
        if not authorized or not reason or job.state != 'failed' or job.message in self.queue.leases:
            raise ValueError('redrive denied')
        # New transport generation, same effect identity. Historical DLQ remains intact.
        old_message = job.message
        job.generation += 1
        job.message = f'{old_message}/redrive/{job.generation}'
        job.redrives.append((job.generation, reason, job.effect_key))
        job.attempts, job.next_at, job.state = 0, 0, 'ready'
