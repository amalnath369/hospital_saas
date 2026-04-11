"""
hospital_config.py — HospitalConfig value object.

All Tier-1 self-service settings that a hospital admin configures from their
settings panel — no developer needed.  PRD §18 Tier-1.

Design
------
HospitalConfig is a value object (frozen dataclass): it holds no identity,
equality is by value, and it cannot be mutated in place.  The Hospital
aggregate owns one HospitalConfig.  To change a setting, the aggregate
replaces the entire config object via Hospital.update_config().

Every field has a safe default so a freshly onboarded hospital works
out-of-the-box without any configuration step.

Validation is enforced in __post_init__ — invalid values raise
BusinessRuleViolation at construction time, never silently clamped.

PRD §18 Tier-1 settings covered
---------------------------------
Setting                     Field                   Allowed range / options
Consultation fee mode       consultation_fee_mode   NONE / PRE_PAYMENT / POST_PAYMENT
No-show policy              no_show_policy          REFUND / NO_REFUND / CREDIT_TO_WALLET
GPS check-in radius         gps_checkin_radius_m    50 – 500 metres  (default 100)
Shift timings               shifts                  list of ShiftConfig
SMS language                sms_language            ENGLISH / MALAYALAM / HINDI / TAMIL / TELUGU
Doctor slot duration        slot_duration_minutes   10 / 15 / 20 / 30
Enabled payment modes       payment_modes           subset of PaymentMode
OT turnover buffer          ot_turnover_buffer_min  30 / 45 / 60 minutes
Vitals — mandatory fields   mandatory_vitals        subset of VitalField
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import FrozenSet

from .enums import (
    ConsultationFeeMode,        
    NoShowPolicy,
    SmsLanguage,
    PaymentMode,
    OtTurnoverBuffer,
    VitalField,
)



# ──────────────────────────────────────────────────────────────────────────────
# Shift configuration sub-value-object
# ──────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True, slots=True, kw_only=True)
class ShiftConfig:
    """
    A single shift definition.

    PRD §18 — Hospital configures shift timings.  Default three-shift system:
      Morning:  06:00 – 14:00
      Evening:  14:00 – 22:00
      Night:    22:00 – 06:00

    start_hour and end_hour are in 24-hour format (0–23).
    A shift that crosses midnight has end_hour < start_hour (e.g. 22 → 6).
    """
    name:       str
    start_hour: int   # 0–23
    end_hour:   int   # 0–23

    def __post_init__(self) -> None:
        if not (0 <= self.start_hour <= 23):
            raise ValueError(f"ShiftConfig.start_hour must be 0-23, got {self.start_hour}")
        if not (0 <= self.end_hour <= 23):
            raise ValueError(f"ShiftConfig.end_hour must be 0-23, got {self.end_hour}")
        if self.start_hour == self.end_hour:
            raise ValueError(
                f"ShiftConfig start and end hours cannot be equal ({self.start_hour})."
            )
        if not self.name.strip():
            raise ValueError("ShiftConfig.name cannot be empty.")


_DEFAULT_SHIFTS: tuple[ShiftConfig, ...] = (
    ShiftConfig(name="Morning", start_hour=6,  end_hour=14),
    ShiftConfig(name="Evening", start_hour=14, end_hour=22),
    ShiftConfig(name="Night",   start_hour=22, end_hour=6),
)

_VALID_SLOT_DURATIONS: frozenset[int] = frozenset({10, 15, 20, 30})

_DEFAULT_MANDATORY_VITALS: frozenset[VitalField] = frozenset({
    VitalField.BP_SYSTOLIC,
    VitalField.BP_DIASTOLIC,
    VitalField.TEMPERATURE,
    VitalField.SPO2,
    VitalField.PULSE_RATE,
    VitalField.WEIGHT,
})

_DEFAULT_PAYMENT_MODES: frozenset[PaymentMode] = frozenset(PaymentMode)


# ──────────────────────────────────────────────────────────────────────────────
# HospitalConfig value object
# ──────────────────────────────────────────────────────────────────────────────

@dataclass(frozen=True, slots=True, kw_only=True)
class HospitalConfig:
    """
    Immutable value object holding all Tier-1 self-service settings.

    Replace entirely to change a setting — never mutate in place.
    The Hospital aggregate owns this via a hospital_config attribute.

    All defaults produce a working hospital configuration out-of-the-box.
    """

    # ── consultation and payment ──────────────────────────────────────
    consultation_fee_mode: ConsultationFeeMode = field(
        default=ConsultationFeeMode.POST_PAYMENT
    )
    no_show_policy: NoShowPolicy = field(
        default=NoShowPolicy.CREDIT_TO_WALLET
    )
    no_show_window_minutes: int = field(default=30)
    """
    Minutes after slot time within which patient must check in.
    After this window, patient is automatically marked as no-show.
    PRD §4.4 — default 30 minutes.
    """

    payment_modes: FrozenSet[PaymentMode] = field(
        default=_DEFAULT_PAYMENT_MODES
    )

    # ── check-in ─────────────────────────────────────────────────────
    gps_checkin_radius_m: int = field(default=100)
    """GPS radius in metres within which the patient must be to check in. PRD §4.3."""

    # ── scheduling ───────────────────────────────────────────────────
    slot_duration_minutes: int = field(default=15)
    """Doctor appointment slot duration. Must be one of: 10, 15, 20, 30."""

    # ── shifts ───────────────────────────────────────────────────────
    shifts: tuple[ShiftConfig, ...] = field(default=_DEFAULT_SHIFTS)

    # ── communication ─────────────────────────────────────────────────
    sms_language: SmsLanguage = field(default=SmsLanguage.ENGLISH)

    # ── vitals ───────────────────────────────────────────────────────
    mandatory_vitals: FrozenSet[VitalField] = field(
        default=_DEFAULT_MANDATORY_VITALS
    )

    # ── OT ───────────────────────────────────────────────────────────
    ot_turnover_buffer_min: OtTurnoverBuffer = field(
        default=OtTurnoverBuffer.THIRTY
    )

    def __post_init__(self) -> None:
        # GPS radius: 50–500 metres
        if not (50 <= self.gps_checkin_radius_m <= 500):
            raise ValueError(
                f"gps_checkin_radius_m must be between 50 and 500, "
                f"got {self.gps_checkin_radius_m}."
            )

        # Slot duration: must be one of the four allowed values
        if self.slot_duration_minutes not in _VALID_SLOT_DURATIONS:
            raise ValueError(
                f"slot_duration_minutes must be one of {sorted(_VALID_SLOT_DURATIONS)}, "
                f"got {self.slot_duration_minutes}."
            )

        # No-show window: at least 5 minutes, at most 120 minutes
        if not (5 <= self.no_show_window_minutes <= 120):
            raise ValueError(
                f"no_show_window_minutes must be between 5 and 120, "
                f"got {self.no_show_window_minutes}."
            )

        # At least one shift must be defined
        if not self.shifts:
            raise ValueError("Hospital must have at least one shift defined.")

        # At least one payment mode must be active
        if not self.payment_modes:
            raise ValueError("Hospital must have at least one payment mode enabled.")

    # ── convenience factories ─────────────────────────────────────────

    @classmethod
    def defaults(cls) -> "HospitalConfig":
        """Return a fully-defaulted config suitable for onboarding."""
        return cls()

    def with_consultation_fee_mode(
        self, mode: ConsultationFeeMode
    ) -> "HospitalConfig":
        """Return a new HospitalConfig with consultation_fee_mode replaced."""
        return HospitalConfig(
            consultation_fee_mode=mode,
            no_show_policy=self.no_show_policy,
            no_show_window_minutes=self.no_show_window_minutes,
            payment_modes=self.payment_modes,
            gps_checkin_radius_m=self.gps_checkin_radius_m,
            slot_duration_minutes=self.slot_duration_minutes,
            shifts=self.shifts,
            sms_language=self.sms_language,
            mandatory_vitals=self.mandatory_vitals,
            ot_turnover_buffer_min=self.ot_turnover_buffer_min,
        )

    def with_no_show_policy(self, policy: NoShowPolicy) -> "HospitalConfig":
        """Return a new HospitalConfig with no_show_policy replaced."""
        return HospitalConfig(
            consultation_fee_mode=self.consultation_fee_mode,
            no_show_policy=policy,
            no_show_window_minutes=self.no_show_window_minutes,
            payment_modes=self.payment_modes,
            gps_checkin_radius_m=self.gps_checkin_radius_m,
            slot_duration_minutes=self.slot_duration_minutes,
            shifts=self.shifts,
            sms_language=self.sms_language,
            mandatory_vitals=self.mandatory_vitals,
            ot_turnover_buffer_min=self.ot_turnover_buffer_min,
        )

    def with_gps_radius(self, radius_m: int) -> "HospitalConfig":
        """Return a new HospitalConfig with gps_checkin_radius_m replaced."""
        return HospitalConfig(
            consultation_fee_mode=self.consultation_fee_mode,
            no_show_policy=self.no_show_policy,
            no_show_window_minutes=self.no_show_window_minutes,
            payment_modes=self.payment_modes,
            gps_checkin_radius_m=radius_m,
            slot_duration_minutes=self.slot_duration_minutes,
            shifts=self.shifts,
            sms_language=self.sms_language,
            mandatory_vitals=self.mandatory_vitals,
            ot_turnover_buffer_min=self.ot_turnover_buffer_min,
        )

    def is_payment_mode_enabled(self, mode: PaymentMode) -> bool:
        return mode in self.payment_modes

    def is_vital_mandatory(self, vital: VitalField) -> bool:
        return vital in self.mandatory_vitals
