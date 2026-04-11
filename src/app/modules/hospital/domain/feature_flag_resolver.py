"""
feature_flag_resolver.py — FeatureFlagResolver domain service.

Answers one question: is a given module currently active for this hospital?

Two inputs determine the answer:
  1. The hospital's subscription plan → the baseline set of modules.
  2. Super admin overrides stored on the Hospital aggregate (modules_enabled).

The resolver is a pure, stateless domain service — no I/O, no side effects.
The application layer is responsible for loading the Hospital aggregate and
passing it here.  The result is Redis-cached at the application layer
(key: modules:{hospital_id}, TTL 1 hour — PRD §2.4 feature flag caching).

Access control flow (PRD §18)
------------------------------
  API request arrives
       ↓
  application layer loads Hospital aggregate (from DB or Redis)
       ↓
  FeatureFlagResolver.is_enabled(hospital, flag)
       ↓
  True  → proceed
  False → raise Unauthorized (403) before handler executes

Plan baseline (PRD §1.3)
--------------------------
STARTER    — no optional modules (queue, UHID, check-in only)
CLINIC     — WhatsApp, Lab, Pharmacy, Billing, Online Booking
HOSPITAL   — Clinic + IPD, Casualty, Radiology
ENTERPRISE — all modules

Super admin can grant any module above plan (trial, custom deal) or revoke
any module below plan (restriction) via toggle_feature_flag command.
"""
from __future__ import annotations

from modules.hospital.domain.enums import FeatureFlag, HospitalStatus
from modules.hospital.domain.hospital import Hospital
from shared_kernel.domain.exceptions.base_exceptions import (
    BusinessRuleViolation,
    Unauthorized,
)


class FeatureFlagResolver:
    """
    Pure domain service — no state, no dependencies.

    Usage::

        resolver = FeatureFlagResolver()

        # Simple check — returns bool
        if resolver.is_enabled(hospital, FeatureFlag.LAB):
            ...

        # Guard — raises Unauthorized(403) if module is off
        resolver.require(hospital, FeatureFlag.OT, actor_role="doctor")

        # Batch check — returns only the flags that are currently active
        active = resolver.active_flags(hospital)
    """

    # ── primary check ────────────────────────────────────────────────

    def is_enabled(self, hospital: Hospital, flag: FeatureFlag) -> bool:
        """
        Return True if the module represented by ``flag`` is active for this hospital.

        A module is active when ALL of the following hold:
          * The hospital status is ACTIVE (not ONBOARDING / SUSPENDED / DEACTIVATED).
          * The flag is present in hospital.modules_enabled.

        ONBOARDING hospitals are intentionally blocked — the system is not yet
        live, so no clinical module should be accessible.
        """
        if hospital.status != HospitalStatus.ACTIVE:
            return False
        return flag in hospital.modules_enabled

    # ── guard — raises on failure ─────────────────────────────────────

    def require(
        self,
        hospital: Hospital,
        flag: FeatureFlag,
        actor_role: str = "unknown",
    ) -> None:
        """
        Assert the module is enabled.  Raises if not.

        Raises
        ------
        BusinessRuleViolation (422)  if hospital is not ACTIVE.
        Unauthorized (403)           if the module flag is off.

        This is the method called by FastAPI dependencies before any
        module endpoint executes.
        """
        if hospital.status == HospitalStatus.SUSPENDED:
            raise BusinessRuleViolation(
                rule="HOSPITAL_SUSPENDED",
                message=(
                    f"Access denied — hospital {hospital.id} is suspended. "
                    "Contact support to reactivate."
                ),
                detail={"hospital_id": str(hospital.id), "status": hospital.status.value},
            )

        if hospital.status == HospitalStatus.DEACTIVATED:
            raise BusinessRuleViolation(
                rule="HOSPITAL_DEACTIVATED",
                message=f"Hospital {hospital.id} has been permanently deactivated.",
                detail={"hospital_id": str(hospital.id)},
            )

        if hospital.status == HospitalStatus.ONBOARDING:
            raise BusinessRuleViolation(
                rule="HOSPITAL_ONBOARDING",
                message=(
                    f"Hospital {hospital.id} is still in onboarding. "
                    "Complete all onboarding steps before accessing modules."
                ),
                detail={
                    "hospital_id": str(hospital.id),
                    "onboarding_state": hospital.onboarding_state.value,
                },
            )

        if flag not in hospital.modules_enabled:
            raise Unauthorized(
                actor_role=actor_role,
                required_permission=flag.value,
                detail={
                    "hospital_id": str(hospital.id),
                    "module": flag.value,
                    "plan": hospital.plan.value,
                    "hint": (
                        "This module is not included in the hospital's current plan. "
                        "Upgrade the plan or contact support to enable it."
                    ),
                },
            )

    # ── batch helpers ─────────────────────────────────────────────────

    def active_flags(self, hospital: Hospital) -> frozenset[FeatureFlag]:
        """
        Return the full set of currently active flags for this hospital.

        Returns an empty frozenset if the hospital is not ACTIVE.
        Used to build the Redis cache entry (modules:{hospital_id}).
        """
        if hospital.status != HospitalStatus.ACTIVE:
            return frozenset()
        return frozenset(hospital.modules_enabled)

    def inactive_flags(self, hospital: Hospital) -> frozenset[FeatureFlag]:
        """
        Return all flags that are NOT currently enabled.
        Useful for the super admin UI to show what can be turned on.
        """
        return frozenset(FeatureFlag) - self.active_flags(hospital)
