from __future__ import annotations
from dataclasses import dataclass, field
import uuid

from shared_kernel.domain.primitives.base_domain_event import DomainEvent



@dataclass(frozen=True, slots=True, kw_only=True)
class HospitalCreated(DomainEvent):
    """Fired once when a new hospital tenant is provisioned."""
    hospital_name: str = field(default="")
    plan:          str = field(default="")
    slug:          str = field(default="")


@dataclass(frozen=True, slots=True, kw_only=True)
class HospitalSuspended(DomainEvent):
    """Fired when super admin suspends the hospital. Blocks all module access."""
    suspended_by: uuid.UUID = field(default_factory=uuid.uuid4)
    reason:       str       = field(default="")


@dataclass(frozen=True, slots=True, kw_only=True)
class HospitalReactivated(DomainEvent):
    """Fired when super admin lifts the suspension."""
    reactivated_by: uuid.UUID = field(default_factory=uuid.uuid4)


@dataclass(frozen=True, slots=True, kw_only=True)
class HospitalDeactivated(DomainEvent):
    """Fired when hospital is permanently closed. Irreversible."""
    deactivated_by: uuid.UUID = field(default_factory=uuid.uuid4)
    reason:         str       = field(default="")


@dataclass(frozen=True, slots=True, kw_only=True)
class FeatureFlagToggled(DomainEvent):
    """Fired when super admin enables or disables a module for a hospital."""
    flag:       str       = field(default="")
    enabled:    bool      = field(default=False)
    toggled_by: uuid.UUID = field(default_factory=uuid.uuid4)


@dataclass(frozen=True, slots=True, kw_only=True)
class SubscriptionPlanChanged(DomainEvent):
    """Fired when a hospital's subscription plan is upgraded or downgraded."""
    old_plan:   str       = field(default="")
    new_plan:   str       = field(default="")
    changed_by: uuid.UUID = field(default_factory=uuid.uuid4)


@dataclass(frozen=True, slots=True, kw_only=True)
class OnboardingAdvanced(DomainEvent):
    """Fired at each onboarding step completion."""
    to_state: str = field(default="")


@dataclass(frozen=True, slots=True, kw_only=True)
class OnboardingCompleted(DomainEvent):
    """Fired when onboarding reaches COMPLETE and hospital goes ACTIVE."""
    hospital_name: str = field(default="")

