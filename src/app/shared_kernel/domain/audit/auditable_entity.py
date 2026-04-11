"""
auditable_entity.py — AuditableEntity: AggregateRoot + full audit trail.
kw_only=True throughout so required fields (hospital_id, created_by) work
alongside defaulted inherited fields (id, version).
"""
from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from shared_kernel.domain.primitives.base_aggregate import AggregateRoot
from shared_kernel.domain.primitives.base_domain_event import DomainEvent


@dataclass(frozen=True, slots=True, kw_only=True)
class EntityDeleted(DomainEvent):
    entity_type: str       = field(default="")
    deleted_by:  uuid.UUID = field(default_factory=uuid.uuid4)
    reason:      str       = field(default="")


@dataclass(eq=False, slots=True, kw_only=True)
class AuditableEntity(AggregateRoot):
    """All clinical/financial aggregates extend this."""
    hospital_id: uuid.UUID
    created_by:  uuid.UUID
    created_at:  datetime       = field(default_factory=lambda: datetime.now(tz=timezone.utc), init=False)
    updated_by:  uuid.UUID|None = field(default=None, init=False)
    updated_at:  datetime|None  = field(default=None, init=False)
    deleted_by:  uuid.UUID|None = field(default=None, init=False)
    deleted_at:  datetime|None  = field(default=None, init=False)

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None

    def _mark_updated(self, updated_by: uuid.UUID) -> None:
        self.updated_by = updated_by
        self.updated_at = datetime.now(tz=timezone.utc)

    def soft_delete(self, deleted_by: uuid.UUID, reason: str = "") -> None:
        if self.is_deleted:
            raise RuntimeError(f"{type(self).__qualname__} {self.id!s} is already deleted.")
        now = datetime.now(tz=timezone.utc)
        self.deleted_by = deleted_by
        self.deleted_at = now
        self.updated_by = deleted_by
        self.updated_at = now
        self.register_event(EntityDeleted(
            aggregate_id=self.id,
            hospital_id=self.hospital_id,
            entity_type=type(self).__qualname__,
            deleted_by=deleted_by,
            reason=reason,
        ))