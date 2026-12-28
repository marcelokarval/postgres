"""Synthetic event contracts. No database, network or queue implementation."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable
from collections.abc import Mapping


class Quarantine(ValueError):
    pass


class ResyncRequired(ValueError):
    pass


class CapabilityUnavailable(RuntimeError):
    """The jobs profile cannot be enabled from the supplied probe result."""


@dataclass(frozen=True)
class PgmqProbeResult:
    version: str
    round_trip: bool


def require_pgmq(probe, expected_version):
    """Fail closed on missing/incompatible capability or unsuccessful round trip.

    The caller supplies the probe; a double exercises this policy offline. A real
    jobs profile must supply its own version inspection and isolated queue smoke.
    """
    if not isinstance(expected_version, str) or not expected_version.strip():
        raise CapabilityUnavailable('expected PGMQ version is required')
    try:
        result = probe()
    except Exception as exc:
        raise CapabilityUnavailable('PGMQ probe failed') from exc
    if (not isinstance(result, PgmqProbeResult) or result.version != expected_version
            or result.round_trip is not True):
        raise CapabilityUnavailable('PGMQ unavailable or incompatible')
    return result


def consume_offline(payload, registry, probe, expected_version, effect):
    """Illustrate fail-closed ordering; neither probe nor effect is implemented here."""
    require_pgmq(probe, expected_version)
    event = registry.decode(payload)
    return effect(event)


@dataclass(frozen=True)
class Envelope:
    version: int
    event_id: str
    kind: str
    occurred_at: datetime
    tenant: str
    correlation: str
    reference: str


class Registry:
    def __init__(self):
        self.adapters: dict[tuple[str, int], Callable] = {}

    def register(self, kind, version, adapter):
        if not isinstance(kind, str) or not kind.strip() or kind != kind.strip() or type(version) is not int or version < 1 or not callable(adapter):
            raise ValueError('invalid schema registration')
        key = (kind, version)
        if key in self.adapters:
            raise ValueError('duplicate schema')
        self.adapters[key] = adapter

    def decode(self, payload):
        try:
            if not isinstance(payload, Mapping):
                raise ValueError('envelope must be a mapping')
            key = (payload['kind'], payload['version'])
            if not isinstance(key[0], str) or not key[0].strip() or key[0] != key[0].strip():
                raise ValueError('invalid kind')
            if type(key[1]) is not int or key[1] < 1:
                raise ValueError('invalid version')
            adapter = self.adapters[key]
            event = adapter(payload)
            if not isinstance(event, Envelope) or type(event.version) is not int or (event.kind, event.version) != key:
                raise ValueError('adapter changed schema identity')
            if not all(isinstance(v, str) and v.strip() for v in (event.event_id, event.kind, event.tenant, event.correlation, event.reference)):
                raise ValueError('missing envelope field')
            if not isinstance(event.occurred_at, datetime) or event.occurred_at.utcoffset() is None:
                raise ValueError('timestamp must be timezone aware')
            return event
        except (KeyError, TypeError, ValueError) as exc:
            raise Quarantine('unsupported or invalid envelope') from exc


@dataclass(frozen=True)
class Cursor:
    version: int
    destination: str
    checkpoint: str
    expires_at: datetime


@dataclass
class Deliveries:
    """Reference model: scan pending per destination, never compare event IDs."""
    pending: dict[tuple[str, str], Envelope] = field(default_factory=dict)
    acknowledged: dict[tuple[str, str], datetime] = field(default_factory=dict)
    events: dict[str, Envelope] = field(default_factory=dict)
    destinations: dict[str, frozenset[str]] = field(default_factory=dict)
    checkpoints: set[tuple[str, str]] = field(default_factory=set)

    def publish(self, event, destinations):
        captured = frozenset(destinations)
        if event.event_id in self.events:
            if self.events[event.event_id] != event or self.destinations[event.event_id] != captured:
                raise ValueError('conflicting publication')
        else:
            self.events[event.event_id] = event
            self.destinations[event.event_id] = captured
        for destination in captured:
            key = (destination, event.event_id)
            if key not in self.acknowledged:
                prior = self.pending.setdefault(key, event)
                if prior != event:
                    raise ValueError('conflicting event identity')

    def catch_up(self, destination, cursor, now, authorized):
        if not isinstance(cursor, Cursor) or type(cursor.version) is not int or cursor.version != 1 or cursor.destination != destination or cursor.expires_at <= now or (destination, cursor.checkpoint) not in self.checkpoints:
            raise ResyncRequired('authorized snapshot and checkpoint required')
        return [event for (dest, _), event in self.pending.items()
                if dest == destination and authorized(destination, event.tenant, event.kind)]

    def ack(self, destination, event_id, now, authorized):
        key = (destination, event_id)
        if key in self.acknowledged:
            if not authorized(destination, event_id):
                raise PermissionError('unauthorized ACK')
            return self.acknowledged[key]
        if key not in self.pending or not authorized(destination, event_id):
            raise PermissionError('unknown or unauthorized ACK')
        self.acknowledged[key] = now
        del self.pending[key]
        return now
