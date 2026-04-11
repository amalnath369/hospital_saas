"""
base_exceptions.py — Domain exception hierarchy.

All exceptions use plain class inheritance from Exception.
http_status and error_code are CLASS-level attributes (not dataclass fields)
so the MRO is simple and __init__ chains cleanly through super().
"""
from __future__ import annotations

import uuid
from typing import Any


class DomainException(Exception):
    http_status: int = 500
    error_code:  str = "DOMAIN_ERROR"

    def __init__(self, message: str, detail: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.detail: dict[str, Any] = detail or {}

    def __str__(self) -> str:  return self.message
    def __repr__(self) -> str: return f"{type(self).__qualname__}(message={self.message!r})"


class EntityNotFound(DomainException):
    http_status = 404
    error_code  = "ENTITY_NOT_FOUND"

    def __init__(self, entity_type: str, entity_id: uuid.UUID | str,
                 extra: dict[str, Any] | None = None) -> None:
        self.entity_type = entity_type
        self.entity_id   = entity_id
        super().__init__(
            f"{entity_type} with id {entity_id!s} was not found.",
            {"entity_type": entity_type, "entity_id": str(entity_id), **(extra or {})},
        )


class BusinessRuleViolation(DomainException):
    http_status = 422
    error_code  = "BUSINESS_RULE_VIOLATION"

    def __init__(self, rule: str, message: str,
                 detail: dict[str, Any] | None = None) -> None:
        self.rule = rule
        super().__init__(message, {"rule": rule, **(detail or {})})


class InvariantViolationException(BusinessRuleViolation):
    http_status = 422
    error_code  = "INVARIANT_VIOLATION"

    def __init__(self, invariant: str, message: str,
                 detail: dict[str, Any] | None = None) -> None:
        self.invariant = invariant
        DomainException.__init__(
            self, message,
            {"invariant": invariant, "rule": invariant, **(detail or {})},
        )


class AllergyConflict(BusinessRuleViolation):
    http_status = 422
    error_code  = "ALLERGY_CONFLICT"

    def __init__(self, medicine_name: str, allergy_name: str,
                 patient_id: uuid.UUID,
                 detail: dict[str, Any] | None = None) -> None:
        self.medicine_name = medicine_name
        self.allergy_name  = allergy_name
        self.patient_id    = patient_id
        DomainException.__init__(
            self,
            f"Prescribing {medicine_name!r} conflicts with the patient's "
            f"documented allergy to {allergy_name!r}. "
            "Override requires a documented reason.",
            {"medicine_name": medicine_name, "allergy_name": allergy_name,
             "patient_id": str(patient_id), "rule": "ALLERGY_HARD_BLOCK",
             **(detail or {})},
        )


class StepDownCriteriaNotMet(InvariantViolationException):
    http_status = 422
    error_code  = "STEP_DOWN_CRITERIA_NOT_MET"

    def __init__(self, unmet_criteria: list[str]) -> None:
        self.unmet_criteria = unmet_criteria
        DomainException.__init__(
            self,
            f"ICU step-down blocked. Unmet criteria: {'; '.join(unmet_criteria)}. "
            "All criteria must be satisfied before ward transfer.",
            {"invariant": "ICU_STEP_DOWN_CRITERIA", "rule": "ICU_STEP_DOWN_CRITERIA",
             "unmet_criteria": unmet_criteria},
        )


class PreOpChecklistIncomplete(InvariantViolationException):
    http_status = 422
    error_code  = "PREOP_CHECKLIST_INCOMPLETE"

    def __init__(self, pending_items: list[str], surgery_id: uuid.UUID) -> None:
        self.pending_items = pending_items
        self.surgery_id    = surgery_id
        DomainException.__init__(
            self,
            f"Surgery {surgery_id!s} cannot proceed — pending pre-op items: "
            f"{', '.join(pending_items)}. "
            "Complete all or apply emergency waiver with two-doctor countersign.",
            {"invariant": "PREOP_CHECKLIST", "rule": "PREOP_CHECKLIST",
             "surgery_id": str(surgery_id), "pending_items": pending_items},
        )


class MLCRecordLocked(DomainException):
    http_status = 423
    error_code  = "MLC_RECORD_LOCKED"

    def __init__(self, aggregate_id: uuid.UUID,
                 aggregate_type: str = "CasualtyEpisode") -> None:
        self.aggregate_id   = aggregate_id
        self.aggregate_type = aggregate_type
        super().__init__(
            f"{aggregate_type} {aggregate_id!s} is an MLC record and is locked "
            "for editing. Only addendums are permitted. "
            "Use the add_mlc_addendum endpoint.",
            {"aggregate_id": str(aggregate_id), "aggregate_type": aggregate_type},
        )


class Unauthorized(DomainException):
    http_status = 403
    error_code  = "UNAUTHORIZED"

    def __init__(self, actor_role: str, required_permission: str,
                 detail: dict[str, Any] | None = None) -> None:
        self.actor_role          = actor_role
        self.required_permission = required_permission
        super().__init__(
            f"Role {actor_role!r} does not have permission: {required_permission!r}.",
            {"actor_role": actor_role, "required_permission": required_permission,
             **(detail or {})},
        )


class AggregateVersionConflict(DomainException):
    http_status = 409
    error_code  = "VERSION_CONFLICT"

    def __init__(self, aggregate_type: str, aggregate_id: uuid.UUID,
                 expected_version: int, actual_version: int) -> None:
        self.aggregate_type   = aggregate_type
        self.aggregate_id     = aggregate_id
        self.expected_version = expected_version
        self.actual_version   = actual_version
        super().__init__(
            f"{aggregate_type} {aggregate_id!s} version conflict: "
            f"expected {expected_version}, found {actual_version}. Reload and retry.",
            {"aggregate_type": aggregate_type, "aggregate_id": str(aggregate_id),
             "expected_version": expected_version, "actual_version": actual_version},
        )


class PaymentRequired(DomainException):
    http_status = 402
    error_code  = "PAYMENT_REQUIRED"

    def __init__(self, gate: str, amount_due: str = "",
                 detail: dict[str, Any] | None = None) -> None:
        self.gate       = gate
        self.amount_due = amount_due
        super().__init__(
            f"Payment required at gate {gate!r}."
            + (f" Amount due: ₹{amount_due}." if amount_due else ""),
            {"gate": gate, "amount_due": amount_due, **(detail or {})},
        )


class ExternalServiceError(DomainException):
    http_status = 502
    error_code  = "EXTERNAL_SERVICE_ERROR"

    def __init__(self, service: str, reason: str,
                 detail: dict[str, Any] | None = None) -> None:
        self.service = service
        self.reason  = reason
        super().__init__(
            f"External service {service!r} failed: {reason}",
            {"service": service, "reason": reason, **(detail or {})},
        )