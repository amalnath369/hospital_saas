"""
base_domain_event.py — DomainEvent: frozen, slotted dataclass.

frozen=True  → immutable after construction (events are historical facts)
slots=True   → memory-efficient; thousands of events may be in flight
kw_only=True → all fields keyword-only; subclasses can't accidentally swap args

Every event carries:
  event_id    — idempotency key for consumers (RabbitMQ at-least-once)
  occurred_at — authoritative domain time (not queue ingestion time)
  hospital_id — multi-tenancy: every event scoped to a hospital
  aggregate_id — links back to the aggregate root that fired it
  version     — schema version for consumer upgrade paths
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


def _utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)


@dataclass(frozen=True, slots=True, kw_only=True)
class DomainEvent:
    """
    Base for all domain events.

    Subclass with @dataclass(frozen=True, slots=True, kw_only=True) and
    add domain-specific fields after the base fields::

        @dataclass(frozen=True, slots=True, kw_only=True)
        class ConsultationSaved(DomainEvent):
            patient_id: uuid.UUID
            doctor_id: uuid.UUID
            prescription_count: int = 0
    """
    event_id:     uuid.UUID = field(default_factory=uuid.uuid4)
    occurred_at:  datetime  = field(default_factory=_utc_now)
    hospital_id:  uuid.UUID = field(default_factory=lambda: uuid.UUID(int=0))
    aggregate_id: uuid.UUID = field(default_factory=lambda: uuid.UUID(int=0))
    version:      int       = field(default=1)

    @property
    def event_type(self) -> str:
        """e.g. ``'consultation.ConsultationSaved'``"""
        module = type(self).__module__.split(".")
        ns = module[-2] if len(module) >= 2 else module[-1]
        return f"{ns}.{type(self).__qualname__}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_type":   self.event_type,
            "event_id":     str(self.event_id),
            "occurred_at":  self.occurred_at.isoformat(),
            "hospital_id":  str(self.hospital_id),
            "aggregate_id": str(self.aggregate_id),
            "version":      self.version,
        }