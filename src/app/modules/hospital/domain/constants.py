from __future__ import annotations  
from .enums import FeatureFlag, HospitalPlan, HospitalStatus, OnboardingState


_PLAN_MODULES: dict[HospitalPlan, frozenset[FeatureFlag]] = {
    HospitalPlan.STARTER: frozenset(),
    HospitalPlan.CLINIC: frozenset({
        FeatureFlag.WHATSAPP,
        FeatureFlag.LAB,
        FeatureFlag.PHARMACY,
        FeatureFlag.ONLINE_BOOKING,
    }),
    HospitalPlan.HOSPITAL: frozenset({
        FeatureFlag.WHATSAPP,
        FeatureFlag.LAB,
        FeatureFlag.PHARMACY,
        FeatureFlag.ONLINE_BOOKING,
        FeatureFlag.PATIENT_WALLET,
        FeatureFlag.IPD,
        FeatureFlag.CASUALTY,
        FeatureFlag.RADIOLOGY,
    }),
    HospitalPlan.ENTERPRISE: frozenset(FeatureFlag),
}

# Onboarding steps in required order — used to enforce forward-only progression
_ONBOARDING_ORDER: list[OnboardingState] = [
    OnboardingState.REGISTERED,
    OnboardingState.CONFIGURED,
    OnboardingState.MODULES_SELECTED,
    OnboardingState.STAFF_ADDED,
    OnboardingState.COMPLETE,
]

