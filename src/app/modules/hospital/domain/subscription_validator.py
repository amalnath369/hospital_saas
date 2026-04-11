"""
subscription_validator.py — SubscriptionValidator domain service.

Answers two questions:
  1. Is a hospital's current plan sufficient to access a given module?
  2. If the hospital downgrades to a new plan, which modules will be lost?

This service operates purely on plan definitions — it does NOT touch the
Hospital aggregate directly and has no side effects.  The Hospital.change_plan()
method is the aggregate behaviour that enforces the actual change.

Why a separate service?
-----------------------
The aggregate enforces the invariant (modules removed on downgrade).
This service lets the application layer pre-validate and inform the user
BEFORE the command is dispatched — so the UI can show a warning:
  "Downgrading to CLINIC will remove: OT, ICU, Blood Bank, Multi-Branch."

PRD references
--------------
§1.3  — pricing and module inclusion per plan
§18   — three-tier customisation model (Tier-2 = feature flags)
"""
from __future__ import annotations

from dataclasses import dataclass

from modules.hospital.domain.constants import _PLAN_MODULES, _PLAN_ORDER
from modules.hospital.domain.enums import FeatureFlag, HospitalPlan
from shared_kernel.domain.exceptions.base_exceptions import BusinessRuleViolation


@dataclass(frozen=True)
class DowngradeImpact:
    """
    Result of simulate_downgrade().

    Attributes
    ----------
    modules_to_remove   Flags that will be disabled after downgrade.
    modules_to_keep     Flags that survive the downgrade.
    is_safe             True if no modules are lost (upgrade or same plan).
    """
    modules_to_remove: frozenset[FeatureFlag]
    modules_to_keep:   frozenset[FeatureFlag]

    @property
    def is_safe(self) -> bool:
        return len(self.modules_to_remove) == 0


class SubscriptionValidator:
    """
    Pure domain service — no I/O, no side effects.

    Usage::

        validator = SubscriptionValidator()

        # Check if a module is included in a plan
        validator.plan_includes(HospitalPlan.CLINIC, FeatureFlag.LAB)  # True

        # Check if a module can be accessed with current plan
        # (accounts for super-admin overrides already in modules_enabled)
        validator.can_access(hospital.plan, hospital.modules_enabled, FeatureFlag.OT)

        # Show what will be lost before confirming a downgrade
        impact = validator.simulate_downgrade(
            current_plan=HospitalPlan.ENTERPRISE,
            new_plan=HospitalPlan.CLINIC,
            current_modules=hospital.modules_enabled,
        )
        if not impact.is_safe:
            # surface impact.modules_to_remove to the caller
            ...
    """

    # ── plan baseline queries ─────────────────────────────────────────

    def plan_includes(self, plan: HospitalPlan, flag: FeatureFlag) -> bool:
        """Return True if the flag is in the baseline for the given plan."""
        return flag in _PLAN_MODULES[plan]

    def baseline_for(self, plan: HospitalPlan) -> frozenset[FeatureFlag]:
        """Return the full module baseline for a plan."""
        return _PLAN_MODULES[plan]

    def is_upgrade(self, from_plan: HospitalPlan, to_plan: HospitalPlan) -> bool:
        return _PLAN_ORDER.index(to_plan) > _PLAN_ORDER.index(from_plan)

    def is_downgrade(self, from_plan: HospitalPlan, to_plan: HospitalPlan) -> bool:
        return _PLAN_ORDER.index(to_plan) < _PLAN_ORDER.index(from_plan)

    # ── access check (accounts for super-admin overrides) ────────────

    def can_access(
        self,
        plan: HospitalPlan,
        modules_enabled: set[FeatureFlag],
        flag: FeatureFlag,
    ) -> bool:
        """
        True if the hospital can access the module.

        A module is accessible if it's in modules_enabled.
        modules_enabled is the source of truth — it already reflects both the
        plan baseline and any super-admin overrides (Hospital.change_plan()
        and Hospital.enable_module() / disable_module() both write to it).
        The plan parameter is accepted for context but is not the primary check.
        """
        return flag in modules_enabled

    def assert_can_access(
        self,
        plan: HospitalPlan,
        modules_enabled: set[FeatureFlag],
        flag: FeatureFlag,
    ) -> None:
        """
        Assert the module is accessible.  Raises BusinessRuleViolation if not.

        Used in application-layer pre-checks before expensive operations
        (e.g. before creating an OT scheduling command).
        """
        if not self.can_access(plan, modules_enabled, flag):
            raise BusinessRuleViolation(
                rule="MODULE_NOT_IN_PLAN",
                message=(
                    f"Module {flag.value!r} is not enabled for plan {plan.value!r}. "
                    "Upgrade the subscription or enable the flag via super admin."
                ),
                detail={
                    "plan": plan.value,
                    "module": flag.value,
                    "baseline": [f.value for f in _PLAN_MODULES[plan]],
                },
            )

    # ── downgrade simulation ──────────────────────────────────────────

    def simulate_downgrade(
        self,
        current_plan: HospitalPlan,
        new_plan: HospitalPlan,
        current_modules: set[FeatureFlag],
    ) -> DowngradeImpact:
        """
        Calculate the impact of changing from ``current_plan`` to ``new_plan``.

        Works for both upgrades and downgrades.
        For upgrades, modules_to_remove will be empty.

        The caller (application layer) should surface modules_to_remove to the
        super admin UI before dispatching the ChangePlanCommand, giving the
        admin a chance to confirm or abort.

        Example::

            impact = validator.simulate_downgrade(
                current_plan=HospitalPlan.ENTERPRISE,
                new_plan=HospitalPlan.CLINIC,
                current_modules=hospital.modules_enabled,
            )
            # impact.modules_to_remove = {OT, ICU, BLOOD_BANK, MULTI_BRANCH, CASUALTY, ...}
            # impact.is_safe = False
        """
        new_baseline = _PLAN_MODULES[new_plan]

        if self.is_downgrade(current_plan, new_plan):
            # Modules that are currently enabled but NOT in the new plan baseline
            # will be stripped by Hospital.change_plan()
            to_remove = frozenset(m for m in current_modules if m not in new_baseline)
            to_keep   = frozenset(m for m in current_modules if m in new_baseline)
        else:
            # Upgrade or same plan — nothing is removed
            to_remove = frozenset()
            to_keep   = frozenset(current_modules)

        return DowngradeImpact(
            modules_to_remove=to_remove,
            modules_to_keep=to_keep,
        )

    def validate_plan_change(
        self,
        current_plan: HospitalPlan,
        new_plan: HospitalPlan,
        current_modules: set[FeatureFlag],
        *,
        require_explicit_confirmation: bool = True,
    ) -> DowngradeImpact:
        """
        Validate a plan change and raise if a destructive downgrade would occur
        without explicit confirmation.

        Parameters
        ----------
        require_explicit_confirmation
            When True (default), raises if modules would be lost.
            Set to False when the caller has already confirmed the impact
            (e.g. admin clicked "Yes, I understand" on the warning dialog).

        Raises
        ------
        BusinessRuleViolation  if new_plan == current_plan (no-op change).
        BusinessRuleViolation  if require_explicit_confirmation=True and
                               modules would be lost on downgrade.
        """
        if new_plan == current_plan:
            raise BusinessRuleViolation(
                rule="PLAN_UNCHANGED",
                message=f"New plan {new_plan.value!r} is the same as the current plan.",
                detail={"plan": current_plan.value},
            )

        impact = self.simulate_downgrade(current_plan, new_plan, current_modules)

        if require_explicit_confirmation and not impact.is_safe:
            raise BusinessRuleViolation(
                rule="DESTRUCTIVE_DOWNGRADE",
                message=(
                    f"Downgrading from {current_plan.value!r} to {new_plan.value!r} "
                    f"will disable {len(impact.modules_to_remove)} module(s): "
                    f"{', '.join(sorted(f.value for f in impact.modules_to_remove))}. "
                    "Re-submit with confirmed=True to proceed."
                ),
                detail={
                    "current_plan": current_plan.value,
                    "new_plan": new_plan.value,
                    "modules_to_remove": [f.value for f in impact.modules_to_remove],
                    "modules_to_keep": [f.value for f in impact.modules_to_keep],
                },
            )

        return impact
