"""
hospital.py — Hospital aggregate.

The Hospital is the root tenant entity.  Every other aggregate in the system
carries hospital_id — this is that anchor.

Responsibilities
----------------
* Holds the subscription plan and the set of active feature flags (modules).
* Tracks onboarding progression from REGISTERED → COMPLETE.
* Can be suspended / reactivated by a super admin.
* Emits domain events so the rest of the system can react without coupling.

Plan → module baseline  (PRD §1.3)
-----------------------------------
STARTER      Core platform only (queue, UHID, check-in).
CLINIC       Core + EMR + Lab + Pharmacy + Billing.
HOSPITAL     Clinic + IPD + Casualty + Radiology.
ENTERPRISE   All modules.

Super admin can override the plan baseline per hospital via feature flags
(PRD §18 Tier-2): enable a module below plan (e.g. trial) or disable one
above plan (e.g. restriction).

Invariants enforced
-------------------
* A SUSPENDED or DEACTIVATED hospital cannot have modules toggled.
* A DEACTIVATED hospital is permanently closed — cannot be reactivated.
* Onboarding can only advance forward, never backward.
* Plan downgrade automatically removes modules not in the new plan baseline.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from shared_kernel.domain.audit.auditable_entity import AuditableEntity
from shared_kernel.domain.exceptions.base_exceptions import BusinessRuleViolation

from .enums import FeatureFlag, HospitalPlan, HospitalStatus, OnboardingState
from .constants import _PLAN_MODULES, _ONBOARDING_ORDER
from .events import (
    HospitalCreated,
    HospitalSuspended,
    HospitalReactivated,
    HospitalDeactivated,
    FeatureFlagToggled,
    SubscriptionPlanChanged,
    OnboardingAdvanced,
    OnboardingCompleted,
)



@dataclass(eq=False, slots=True, kw_only=True)
class Hospital(AuditableEntity):
    """
    Hospital tenant aggregate.

    Always create via ``Hospital.create()`` — never instantiate directly.
    The factory ensures hospital_id == id (tenant scopes itself).

    Fields
    ------
    name              Display name shown in the UI and on patient documents.
    slug              URL-safe lowercase identifier, unique per deployment.
                      Used in subdomain routing: slug.hmssaas.in
    plan              Current subscription plan.
    status            Lifecycle state.
    onboarding_state  Current onboarding step.
    modules_enabled   Set of active feature flags for this hospital.
                      Seeded from plan baseline at creation; super admin can
                      add or remove individual flags thereafter.
    suspension_reason Populated when status = SUSPENDED.
    """
    name:              str
    slug:              str
    plan:              HospitalPlan
    status:            HospitalStatus   = field(default=HospitalStatus.ONBOARDING)
    onboarding_state:  OnboardingState  = field(default=OnboardingState.REGISTERED)
    modules_enabled:   set[FeatureFlag] = field(default_factory=set)
    suspension_reason: Optional[str]   = field(default=None)

    # ── factory ───────────────────────────────────────────────────────

    @classmethod
    def create(
        cls,
        *,
        name:       str,
        slug:       str,
        plan:       HospitalPlan,
        created_by: uuid.UUID,
    ) -> "Hospital":
        """
        Provision a new hospital tenant.

        Generates the hospital UUID, seeds the module set from the plan
        baseline, and registers ``HospitalCreated``.
        """
        hospital_uuid = uuid.uuid4()
        instance = cls(
            id=hospital_uuid,
            # Multi-tenancy: every AuditableEntity carries hospital_id.
            # For the Hospital aggregate itself, the tenant IS the entity.
            hospital_id=hospital_uuid,
            name=name.strip(),
            slug=slug.strip().lower(),
            plan=plan,
            created_by=created_by,
            modules_enabled=set(_PLAN_MODULES[plan]),
        )
        instance.register_event(HospitalCreated(
            aggregate_id=hospital_uuid,
            hospital_id=hospital_uuid,
            hospital_name=name,
            plan=plan.value,
            slug=slug,
        ))
        return instance

    # ── queries ───────────────────────────────────────────────────────

    def is_module_enabled(self, flag: FeatureFlag) -> bool:
        """True if this module is currently active for this hospital."""
        return flag in self.modules_enabled

    def is_operational(self) -> bool:
        """True if the hospital can accept clinical activity (not suspended/deactivated)."""
        return self.status == HospitalStatus.ACTIVE

    # ── module management (super admin) ───────────────────────────────

    def enable_module(self, flag: FeatureFlag, actor_id: uuid.UUID) -> None:
        """
        Enable a feature flag for this hospital.

        Super admin can enable any module regardless of plan —
        used for trials or one-off arrangements.
        Idempotent: enabling an already-enabled flag is a no-op.
        """
        self._assert_not_deactivated("enable module")
        self._assert_not_suspended("enable module")

        if flag in self.modules_enabled:
            return  # idempotent

        self.modules_enabled.add(flag)
        self._mark_updated(actor_id)
        self._increment_version()
        self.register_event(FeatureFlagToggled(
            aggregate_id=self.id,
            hospital_id=self.hospital_id,
            flag=flag.value,
            enabled=True,
            toggled_by=actor_id,
        ))

    def disable_module(self, flag: FeatureFlag, actor_id: uuid.UUID) -> None:
        """
        Disable a feature flag for this hospital.

        Idempotent: disabling an already-disabled flag is a no-op.
        """
        self._assert_not_deactivated("disable module")

        if flag not in self.modules_enabled:
            return  # idempotent

        self.modules_enabled.discard(flag)
        self._mark_updated(actor_id)
        self._increment_version()
        self.register_event(FeatureFlagToggled(
            aggregate_id=self.id,
            hospital_id=self.hospital_id,
            flag=flag.value,
            enabled=False,
            toggled_by=actor_id,
        ))

    # ── plan management ───────────────────────────────────────────────

    def change_plan(self, new_plan: HospitalPlan, actor_id: uuid.UUID) -> None:
        """
        Change the subscription plan.

        Upgrade: adds plan-baseline modules to modules_enabled.
        Downgrade: removes modules that are NOT in the new plan baseline.
                   Super admin can re-enable individual flags after downgrade
                   via enable_module() if needed.

        Raises BusinessRuleViolation if hospital is deactivated.
        """
        self._assert_not_deactivated("change plan")

        if new_plan == self.plan:
            return  # idempotent

        old_plan = self.plan
        self.plan = new_plan

        new_baseline = _PLAN_MODULES[new_plan]

        if _PLAN_ORDER.index(new_plan) < _PLAN_ORDER.index(old_plan):
            # Downgrade — enforce hard module removal for modules not in new baseline
            self.modules_enabled = {f for f in self.modules_enabled if f in new_baseline}
        else:
            # Upgrade — add new plan baseline modules (keep any extras already enabled)
            self.modules_enabled |= new_baseline

        self._mark_updated(actor_id)
        self._increment_version()
        self.register_event(SubscriptionPlanChanged(
            aggregate_id=self.id,
            hospital_id=self.hospital_id,
            old_plan=old_plan.value,
            new_plan=new_plan.value,
            changed_by=actor_id,
        ))

    # ── suspension / reactivation (super admin) ───────────────────────

    def suspend(self, actor_id: uuid.UUID, reason: str) -> None:
        """
        Suspend the hospital.  All module access is blocked until reactivated.
        Triggered by: payment lapse, policy violation, admin investigation.

        Raises BusinessRuleViolation if already suspended or deactivated.
        """
        self._assert_not_deactivated("suspend")

        if self.status == HospitalStatus.SUSPENDED:
            raise BusinessRuleViolation(
                rule="ALREADY_SUSPENDED",
                message=f"Hospital {self.id} is already suspended.",
                detail={"hospital_id": str(self.id)},
            )

        self.status = HospitalStatus.SUSPENDED
        self.suspension_reason = reason.strip()
        self._mark_updated(actor_id)
        self._increment_version()
        self.register_event(HospitalSuspended(
            aggregate_id=self.id,
            hospital_id=self.hospital_id,
            suspended_by=actor_id,
            reason=reason,
        ))

    def reactivate(self, actor_id: uuid.UUID) -> None:
        """
        Lift suspension and restore normal access.

        Raises BusinessRuleViolation if hospital is not currently suspended.
        """
        if self.status != HospitalStatus.SUSPENDED:
            raise BusinessRuleViolation(
                rule="NOT_SUSPENDED",
                message=(
                    f"Hospital {self.id} cannot be reactivated — "
                    f"current status is {self.status.value!r}, not SUSPENDED."
                ),
                detail={"hospital_id": str(self.id), "status": self.status.value},
            )

        self.status = HospitalStatus.ACTIVE
        self.suspension_reason = None
        self._mark_updated(actor_id)
        self._increment_version()
        self.register_event(HospitalReactivated(
            aggregate_id=self.id,
            hospital_id=self.hospital_id,
            reactivated_by=actor_id,
        ))

    def deactivate(self, actor_id: uuid.UUID, reason: str) -> None:
        """
        Permanently close the hospital.  Irreversible.
        Data retained for 7 years per DPDP Act 2023 (PRD §17.2).

        Raises BusinessRuleViolation if already deactivated.
        """
        self._assert_not_deactivated("deactivate")

        self.status = HospitalStatus.DEACTIVATED
        self.suspension_reason = reason.strip()
        self._mark_updated(actor_id)
        self._increment_version()
        self.register_event(HospitalDeactivated(
            aggregate_id=self.id,
            hospital_id=self.hospital_id,
            deactivated_by=actor_id,
            reason=reason,
        ))

    # ── onboarding ────────────────────────────────────────────────────

    def advance_onboarding(self, to: OnboardingState, actor_id: uuid.UUID) -> None:
        """
        Advance onboarding to the next step.

        Steps must be completed in order — skipping is allowed (e.g. going
        from REGISTERED directly to MODULES_SELECTED) but regression is not.

        When ``to`` is COMPLETE:
          * hospital status transitions to ACTIVE.
          * ``OnboardingCompleted`` event is fired in addition to ``OnboardingAdvanced``.
        """
        self._assert_not_deactivated("advance onboarding")

        current_idx = _ONBOARDING_ORDER.index(self.onboarding_state)
        target_idx  = _ONBOARDING_ORDER.index(to)

        if target_idx <= current_idx:
            raise BusinessRuleViolation(
                rule="ONBOARDING_REGRESSION",
                message=(
                    f"Onboarding cannot go backward. "
                    f"Current: {self.onboarding_state.value!r}, "
                    f"requested: {to.value!r}."
                ),
                detail={
                    "current_state": self.onboarding_state.value,
                    "requested_state": to.value,
                },
            )

        self.onboarding_state = to
        self._mark_updated(actor_id)
        self._increment_version()
        self.register_event(OnboardingAdvanced(
            aggregate_id=self.id,
            hospital_id=self.hospital_id,
            to_state=to.value,
        ))

        if to == OnboardingState.COMPLETE:
            self.status = HospitalStatus.ACTIVE
            self.register_event(OnboardingCompleted(
                aggregate_id=self.id,
                hospital_id=self.hospital_id,
                hospital_name=self.name,
            ))

    # ── internal guards ───────────────────────────────────────────────

    def _assert_not_suspended(self, action: str) -> None:
        if self.status == HospitalStatus.SUSPENDED:
            raise BusinessRuleViolation(
                rule="HOSPITAL_SUSPENDED",
                message=(
                    f"Cannot {action} — hospital {self.id} is suspended. "
                    "Reactivate the hospital first."
                ),
                detail={"hospital_id": str(self.id), "action": action},
            )

    def _assert_not_deactivated(self, action: str) -> None:
        if self.status == HospitalStatus.DEACTIVATED:
            raise BusinessRuleViolation(
                rule="HOSPITAL_DEACTIVATED",
                message=(
                    f"Cannot {action} — hospital {self.id} is permanently deactivated."
                ),
                detail={"hospital_id": str(self.id), "action": action},
            )


# Plan ordering used for upgrade / downgrade logic — must mirror HospitalPlan enum order
_PLAN_ORDER: list[HospitalPlan] = [
    HospitalPlan.STARTER,
    HospitalPlan.CLINIC,
    HospitalPlan.HOSPITAL,
    HospitalPlan.ENTERPRISE,
]
