"""Offline doubles: no transport, scheduling, credentials or external effects."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Lease:
    message: str
    owner: str
    token: int
    until: float


@dataclass
class FakeQueue:
    archived: list = field(default_factory=list)
    dlq: list = field(default_factory=list)
    leases: dict = field(default_factory=dict)
    sequence: int = 0

    def read(self, message, owner, now, until):
        current = self.leases.get(message)
        if not owner or message in self.archived or until <= now or (current is not None and current.until > now):
            raise ValueError('message reserved or invalid lease')
        self.sequence += 1
        lease = Lease(message, owner, self.sequence, until)
        self.leases[message] = lease
        return lease

    def require(self, lease, now):
        current = self.leases.get(lease.message)
        if current is None or current.token != lease.token or current.owner != lease.owner or current.until <= now:
            raise ValueError('lease lost')
        return current

    def set_vt(self, lease, now, until):
        current = self.require(lease, now)
        if until <= now:
            raise ValueError('invalid lease')
        renewed = Lease(current.message, current.owner, current.token, until)
        self.leases[current.message] = renewed
        return renewed

    def archive(self, lease, now):
        self.require(lease, now)
        self.archived.append(lease.message)
        del self.leases[lease.message]


@dataclass
class FakeProvider:
    results: dict = field(default_factory=dict)
    calls: list = field(default_factory=list)

    def lookup(self, key):
        return self.results.get(key, 'unknown')

    def send(self, key):
        self.calls.append(key)
        # Sending may have succeeded even if its response is lost.
        self.results[key] = 'unknown'


def reconcile_before_retry(provider, key):
    """Only a proven absence permits a retry; uncertainty requires review."""
    result = provider.lookup(key)
    if result == 'absent':
        provider.send(key)
        return 'sent'
    return {'succeeded': 'succeeded', 'unknown': 'review'}.get(result, 'review')


def fail_to_dlq(queue, lease, now, diagnostic):
    if not diagnostic:
        raise ValueError('diagnostic required')
    queue.require(lease, now)
    entry = (lease.message, diagnostic)
    existing = [record for record in queue.dlq if record[0] == lease.message]
    if existing and existing != [entry]:
        raise ValueError('conflicting DLQ record')
    if not existing:
        queue.dlq.append(entry)
    queue.archive(lease, now)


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
    redrive_requests: dict = field(default_factory=dict)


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
        lease = self.queue.read(job.message, self.owner, now, now + self.lease_seconds)
        job.attempts += 1
        job.state = 'in_progress'
        return lease

    def _require(self, job, lease):
        if job.state != 'in_progress' or lease.owner != self.owner or lease.message != job.message:
            raise ValueError('job or lease lost')
        return self.queue.require(lease, self.clock())

    def renew(self, job, lease):
        self._require(job, lease)
        now = self.clock()
        return self.queue.set_vt(lease, now, now + self.lease_seconds)

    def finish(self, job, lease, result):
        now = self.clock()
        self._require(job, lease)
        if result == 'succeeded':
            self.queue.archive(lease, now)
            job.state = 'succeeded'
        elif result == 'unknown':
            del self.queue.leases[job.message]
            job.state = 'reconciling'
        elif result == 'permanent' or (result == 'transient' and job.attempts >= job.max_attempts):
            fail_to_dlq(self.queue, lease, now, result)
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

    def recover_expired(self, job, lease):
        """A lost reservation makes the effect unknown until reconciled."""
        current = self.queue.leases.get(job.message)
        if (job.state != 'in_progress' or lease.message != job.message or current is None
                or current.token != lease.token or current.until > self.clock()):
            raise ValueError('lease is not expired current attempt')
        del self.queue.leases[job.message]
        job.state = 'reconciling'

    def reconcile(self, job, result):
        if job.state != 'reconciling':
            raise ValueError('job is not reconciling')
        if result == 'succeeded':
            job.state = 'succeeded'
        elif result == 'absent' and job.attempts < job.max_attempts:
            job.state, job.next_at = 'retry_wait', self.clock()
        elif result not in ('unknown', 'absent'):
            raise ValueError('invalid reconciliation')
        # Unknown and exhausted absence remain in review; no effect is repeated.

    def redrive(self, job, authorized, reason, request_id):
        if not authorized or not isinstance(reason, str) or not reason.strip() or not isinstance(request_id, str) or not request_id.strip():
            raise ValueError('redrive denied')
        previous = job.redrive_requests.get(request_id)
        if previous is not None:
            if previous[0] != reason:
                raise ValueError('conflicting redrive request')
            return previous[1]
        if job.state != 'failed' or job.message in self.queue.leases:
            raise ValueError('redrive denied')
        old_message = job.message
        job.generation += 1
        job.message = f'{old_message}/redrive/{job.generation}'
        job.redrives.append((job.generation, reason, job.effect_key))
        job.redrive_requests[request_id] = (reason, job.generation)
        job.attempts, job.next_at, job.state = 0, 0, 'ready'
        return job.generation
