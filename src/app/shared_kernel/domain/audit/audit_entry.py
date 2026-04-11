"""
audit_entry.py — AuditEntry entity.

@dataclass(eq=False, slots=True, kw_only=True)

field_changes and extra are stored in private slots (_field_changes, _extra)
and exposed via properties that return defensive copies, so callers cannot
mutate internal state through the returned dict reference.

Immutability enforced via _sealed sentinel set at end of __post_init__.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from shared_kernel.domain.primitives.base_entity import Entity
from shared_kernel.domain.audit.audit_action import AuditAction


@dataclass(eq=False, slots=True, kw_only=True)
class AuditEntry(Entity):
    """
    A single immutable audit log entry.  Create via AuditEntry.create().
    After __post_init__ completes the object is sealed; any mutation raises.
    """
    hospital_id:     uuid.UUID
    actor_id:        uuid.UUID
    actor_role:      str
    action:          AuditAction
    module:          str
    aggregate_type:  str
    aggregate_id:    uuid.UUID
    description:     str
    occurred_at:     datetime
    ip_address:      str | None       = field(default=None)
    patient_id:      uuid.UUID | None = field(default=None)
    # Private mutable containers — exposed as read-only via properties
    _field_changes:  dict[str, dict[str, Any]] = field(
        default_factory=dict, init=False, repr=False, compare=False
    )
    _extra:          dict[str, Any] = field(
        default_factory=dict, init=False, repr=False, compare=False
    )
    _sealed:         bool = field(default=False, init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "_sealed", True)

    # ── immutability ──────────────────────────────────────────────────
    def __setattr__(self, name: str, value: Any) -> None:
        if getattr(self, "_sealed", False):
            raise AttributeError(
                f"AuditEntry is immutable — cannot set {name!r} after creation. "
                "Audit entries are append-only historical records."
            )
        object.__setattr__(self, name, value)

    # ── public read-only accessors (defensive copies) ─────────────────
    @property
    def field_changes(self) -> dict[str, dict[str, Any]]:
        return dict(self._field_changes)

    @property
    def extra(self) -> dict[str, Any]:
        return dict(self._extra)

    # kept for backwards-compat naming
    def get_field_changes(self) -> dict[str, dict[str, Any]]:
        return dict(self._field_changes)

    def get_extra(self) -> dict[str, Any]:
        return dict(self._extra)

    # ── factory ───────────────────────────────────────────────────────
    @classmethod
    def create(
        cls,
        *,
        hospital_id:    uuid.UUID,
        actor_id:       uuid.UUID,
        actor_role:     str,
        action:         AuditAction,
        module:         str,
        aggregate_type: str,
        aggregate_id:   uuid.UUID,
        description:    str,
        field_changes:  dict[str, dict[str, Any]] | None = None,
        ip_address:     str | None = None,
        patient_id:     uuid.UUID | None = None,
        extra:          dict[str, Any] | None = None,
    ) -> "AuditEntry":
        entry = cls(
            id=uuid.uuid4(),
            hospital_id=hospital_id,
            actor_id=actor_id,
            actor_role=actor_role,
            action=action,
            module=module,
            aggregate_type=aggregate_type,
            aggregate_id=aggregate_id,
            description=description,
            occurred_at=datetime.now(tz=timezone.utc),
            ip_address=ip_address,
            patient_id=patient_id,
        )
        # Bypass seal to populate private fields immediately after construction
        object.__setattr__(entry, "_sealed",        False)
        object.__setattr__(entry, "_field_changes", dict(field_changes or {}))
        object.__setattr__(entry, "_extra",         dict(extra or {}))
        object.__setattr__(entry, "_sealed",        True)
        return entry

    # ── serialisation ─────────────────────────────────────────────────
    def to_dict(self) -> dict[str, Any]:
        return {
            "entry_id":       str(self.id),
            "hospital_id":    str(self.hospital_id),
            "actor_id":       str(self.actor_id),
            "actor_role":     self.actor_role,
            "action":         str(self.action),
            "module":         self.module,
            "aggregate_type": self.aggregate_type,
            "aggregate_id":   str(self.aggregate_id),
            "description":    self.description,
            "occurred_at":    self.occurred_at.isoformat(),
            "field_changes":  self.field_changes,
            "ip_address":     self.ip_address,
            "patient_id":     str(self.patient_id) if self.patient_id else None,
            "extra":          self.extra,
        }

    def __repr__(self) -> str:
        return (
            f"AuditEntry(action={self.action.value!r}, "
            f"actor_role={self.actor_role!r}, "
            f"aggregate={self.aggregate_type}/{self.aggregate_id!s}, "
            f"at={self.occurred_at.isoformat()!r})"
        )