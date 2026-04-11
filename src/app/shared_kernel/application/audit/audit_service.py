"""
audit_service.py — AuditService ABC.

Application-layer interface for writing and reading the audit log.

Why a service rather than just a repository?
  Command handlers need to log actions without manually threading actor_id,
  hospital_id, and ip_address through every call.  The concrete service
  reads these from the async RequestContext variable (set by middleware) so
  callers only provide domain-specific fields.

PRD §17.1 requirements:
  - Every read/write of patient data logged with user_id, timestamp, IP.
  - Cannot be deleted (no delete method — enforced at DB level by RLS too).
  - Full history: get_patient_trail(), get_mlc_trail().

Usage in command handler::

    await self._audit.log(
        action=AuditAction.ALLERGY_OVERRIDE,
        module="consultation",
        aggregate_type="Consultation",
        aggregate_id=consultation.id,
        description="Doctor overrode Penicillin allergy. Reason: no alternative.",
        patient_id=command.patient_id,
        field_changes={"override_reason": {"before": None, "after": reason}},
    )
    # actor_id, hospital_id, ip_address → injected from RequestContext
"""
from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from typing import Any

from shared_kernel.domain.audit.audit_action import AuditAction
from shared_kernel.domain.audit.audit_entry import AuditEntry


class AuditService(ABC):
    """Application-layer audit logging and retrieval interface."""

    # ── write (append-only) ───────────────────────────────────────────
    @abstractmethod
    async def log(
        self,
        *,
        action:         AuditAction,
        module:         str,
        aggregate_type: str,
        aggregate_id:   uuid.UUID,
        description:    str,
        patient_id:     uuid.UUID | None               = None,
        field_changes:  dict[str, dict[str, Any]] | None = None,
        extra:          dict[str, Any] | None           = None,
    ) -> AuditEntry:
        """
        Write an audit entry.

        actor_id, actor_role, hospital_id, ip_address are injected
        automatically from the async RequestContext by the concrete impl.
        Returns the created entry (useful for tests and chaining).
        """
        ...

    # ── read ──────────────────────────────────────────────────────────
    @abstractmethod
    async def get_patient_trail(
        self,
        patient_id:  uuid.UUID,
        hospital_id: uuid.UUID,
        limit:       int = 100,
        offset:      int = 0,
    ) -> list[AuditEntry]:
        """
        Full audit trail for a patient — clinical, billing, admin events.
        Ordered by occurred_at DESC (most recent first).
        Used for: DPDP right-of-access requests, admin review.
        """
        ...

    @abstractmethod
    async def get_mlc_trail(
        self,
        aggregate_id: uuid.UUID,
        hospital_id:  uuid.UUID,
    ) -> list[AuditEntry]:
        """
        Complete trail for an MLC record.
        Includes: MLC_FLAGGED, all addendums, police intimation, body release.
        Used for: legal/court requests, medico-legal review.
        """
        ...

    @abstractmethod
    async def get_security_trail(
        self,
        hospital_id: uuid.UUID,
        limit:       int = 200,
        offset:      int = 0,
    ) -> list[AuditEntry]:
        """
        Security-sensitive events (AuditAction.is_security_sensitive == True).
        Used for: periodic security review by hospital admin.
        """
        ...