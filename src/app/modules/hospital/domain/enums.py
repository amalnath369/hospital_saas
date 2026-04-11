from __future__ import annotations
from enum import Enum


# Enums for hospital lifecycle and feature flags    

class HospitalPlan(str, Enum):
    """
    Subscription plan tiers.  Determines the default module baseline.
    Super admin can adjust individual flags above or below plan.
    Pricing indicative per PRD §1.3.
    """
    STARTER    = "STARTER"     # Core platform only         
    CLINIC     = "CLINIC"      # + EMR + Lab + Pharmacy + Billing  
    HOSPITAL   = "HOSPITAL"    # + IPD + Casualty + Radiology      
    ENTERPRISE = "ENTERPRISE"  # All modules                       

    def __str__(self) -> str:
        return self.value


class HospitalStatus(str, Enum):
    """
    Lifecycle state of the hospital tenant.

    ONBOARDING   — account created, setup not yet complete.
    ACTIVE        — fully operational, all subscribed modules accessible.
    SUSPENDED     — blocked by super admin (e.g. payment lapse).
                    All module access returns 403 until reactivated.
    DEACTIVATED   — permanently closed.  Data retained for 7 years (DPDP).
                    Cannot be reactivated.
    """
    ONBOARDING  = "ONBOARDING"
    ACTIVE      = "ACTIVE"
    SUSPENDED   = "SUSPENDED"
    DEACTIVATED = "DEACTIVATED"

    def __str__(self) -> str:
        return self.value


class OnboardingState(str, Enum):
    """
    Sequential steps a new hospital must complete before going live.
    Can only advance forward — never regress.
    Completing the final step sets hospital status → ACTIVE.
    """
    REGISTERED       = "REGISTERED"        # Account created by super admin
    CONFIGURED       = "CONFIGURED"        # Tier-1 settings (GPS radius, fee mode, etc.)
    MODULES_SELECTED = "MODULES_SELECTED"  # Feature flags confirmed
    STAFF_ADDED      = "STAFF_ADDED"       # At least one doctor / staff user created
    COMPLETE         = "COMPLETE"          # Hospital is live

    def __str__(self) -> str:
        return self.value


class FeatureFlag(str, Enum):
    """
    Module-level feature flags.  PRD §18 Tier-2.
    Controlled by super admin per hospital, independent of plan baseline.
    """
    WHATSAPP       = "whatsapp_enabled"
    LAB            = "lab_module_enabled"
    PHARMACY       = "pharmacy_module_enabled"
    ONLINE_BOOKING = "online_booking_enabled"
    PATIENT_WALLET = "patient_wallet_enabled"
    OT             = "ot_module_enabled"
    ICU            = "icu_module_enabled"
    CASUALTY       = "casualty_module_enabled"
    BLOOD_BANK     = "blood_bank_enabled"
    MULTI_BRANCH   = "multi_branch_enabled"
    IPD            = "ipd_module_enabled"
    RADIOLOGY      = "radiology_module_enabled"

    def __str__(self) -> str:
        return self.value


# Enums for config fields

class ConsultationFeeMode(str, Enum):
    """
    PRD §4.2 — Three hospital configurations for consultation payment.

    NONE           Token assigned immediately on booking.  No payment required.
    PRE_PAYMENT    Payment must be completed before token is assigned.
    POST_PAYMENT   Token assigned on booking; bill generated after consultation.
    """
    NONE         = "NONE"
    PRE_PAYMENT  = "PRE_PAYMENT"
    POST_PAYMENT = "POST_PAYMENT"

    def __str__(self) -> str:
        return self.value


class NoShowPolicy(str, Enum):
    """
    PRD §4.4 — What happens when a patient does not check in.

    REFUND             Money returned within 3-5 working days.
    NO_REFUND          Fee forfeited; patient receives SMS explanation.
    CREDIT_TO_WALLET   Amount credited to patient wallet for next visit.
                       Recommended — hospital keeps revenue, patient not penalised.
    """
    REFUND           = "REFUND"
    NO_REFUND        = "NO_REFUND"
    CREDIT_TO_WALLET = "CREDIT_TO_WALLET"

    def __str__(self) -> str:
        return self.value


class SmsLanguage(str, Enum):
    """PRD §18 — SMS language preference."""
    ENGLISH   = "ENGLISH"
    MALAYALAM = "MALAYALAM"
    HINDI     = "HINDI"
    TAMIL     = "TAMIL"
    TELUGU    = "TELUGU"

    def __str__(self) -> str:
        return self.value


class PaymentMode(str, Enum):
    """
    PRD §8.2 — Payment modes the hospital accepts.
    Hospital can disable any mode (e.g. a hospital that is cash-only).
    """
    UPI          = "UPI"
    CASH         = "CASH"
    CARD         = "CARD"
    NEFT         = "NEFT"

    def __str__(self) -> str:
        return self.value


class VitalField(str, Enum):
    """
    PRD §5.4 — Nurse vitals recorded before consultation.
    Hospital decides which are mandatory vs optional.
    """
    BP_SYSTOLIC  = "bp_systolic"
    BP_DIASTOLIC = "bp_diastolic"
    TEMPERATURE  = "temperature"
    SPO2         = "spo2"
    PULSE_RATE   = "pulse_rate"
    WEIGHT       = "weight"
    HEIGHT       = "height"
    BLOOD_GLUCOSE = "blood_glucose"
    PAIN_SCORE   = "pain_score"

    def __str__(self) -> str:
        return self.value


class OtTurnoverBuffer(int, Enum):
    """
    PRD §18 — Minutes between OT cases for room cleaning and setup.
    Only three values allowed — prevents accidental misconfiguration.
    """
    THIRTY   = 30
    FORTY_FIVE = 45
    SIXTY    = 60


