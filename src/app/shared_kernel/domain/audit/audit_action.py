"""
audit_action.py — AuditAction enum.

str mixin → stores as plain string in PostgreSQL, JSON serialises cleanly.
Classification properties (is_security_sensitive, is_medico_legal) allow
filtered audit views without hardcoding string comparisons at query sites.
"""
from __future__ import annotations
from enum import Enum


class AuditAction(str, Enum):
    # ── generic CRUD ───────────────────────────────────────────────────
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    DELETE = "DELETE"   # soft-delete only — hard deletes never happen
    READ   = "READ"     # sensitive reads: MLC records, death records

    # ── allergy & prescription ─────────────────────────────────────────
    ALLERGY_OVERRIDE       = "ALLERGY_OVERRIDE"
    PRESCRIPTION_ISSUED    = "PRESCRIPTION_ISSUED"
    PARTIAL_DISPENSE       = "PARTIAL_DISPENSE"

    # ── queue & OPD ───────────────────────────────────────────────────
    PRIORITY_OVERRIDE      = "PRIORITY_OVERRIDE"
    CHECKIN_MANUAL         = "CHECKIN_MANUAL"

    # ── medico-legal ──────────────────────────────────────────────────
    MLC_FLAGGED            = "MLC_FLAGGED"
    MLC_ADDENDUM           = "MLC_ADDENDUM"
    POLICE_INTIMATED       = "POLICE_INTIMATED"

    # ── discharge ─────────────────────────────────────────────────────
    AMA_DISCHARGE          = "AMA_DISCHARGE"
    DISCHARGE_INITIATED    = "DISCHARGE_INITIATED"

    # ── OT ────────────────────────────────────────────────────────────
    EMERGENCY_WAIVER              = "EMERGENCY_WAIVER"
    INSTRUMENT_COUNT_MISMATCH     = "INSTRUMENT_COUNT_MISMATCH"
    IMPLANT_RECORDED              = "IMPLANT_RECORDED"

    # ── critical care ─────────────────────────────────────────────────
    CODE_BLUE_START        = "CODE_BLUE_START"
    CODE_BLUE_INTERVENTION = "CODE_BLUE_INTERVENTION"
    STEP_DOWN_INITIATED    = "STEP_DOWN_INITIATED"

    # ── blood bank ────────────────────────────────────────────────────
    BLOOD_REQUESTED                = "BLOOD_REQUESTED"
    BLOOD_CROSS_MATCHED            = "BLOOD_CROSS_MATCHED"
    BLOOD_ISSUE                    = "BLOOD_ISSUE"
    BLOOD_RETURN                   = "BLOOD_RETURN"
    EMERGENCY_UNCROSSMATCHED_ISSUE = "EMERGENCY_UNCROSSMATCHED_ISSUE"

    # ── lifecycle ─────────────────────────────────────────────────────
    DEATH_CERTIFIED        = "DEATH_CERTIFIED"
    BODY_RELEASED          = "BODY_RELEASED"
    BIRTH_RECORDED         = "BIRTH_RECORDED"
    STILLBIRTH_RECORDED    = "STILLBIRTH_RECORDED"

    # ── consent ───────────────────────────────────────────────────────
    CONSENT_SIGNED         = "CONSENT_SIGNED"
    CONSENT_WITHDRAWN      = "CONSENT_WITHDRAWN"

    # ── financial ─────────────────────────────────────────────────────
    PAYMENT_RECORDED          = "PAYMENT_RECORDED"
    INVOICE_FROZEN            = "INVOICE_FROZEN"
    INSURANCE_PRE_AUTH        = "INSURANCE_PRE_AUTH"
    INSURANCE_CLAIM_SUBMITTED = "INSURANCE_CLAIM_SUBMITTED"
    REFUND_ISSUED             = "REFUND_ISSUED"

    # ── pharmacy / stock ──────────────────────────────────────────────
    STOCK_ADJUSTMENT       = "STOCK_ADJUSTMENT"
    NARCOTICS_DISPENSED    = "NARCOTICS_DISPENSED"
    EXPIRY_QUARANTINE      = "EXPIRY_QUARANTINE"

    # ── identity & access ─────────────────────────────────────────────
    ROLE_ASSIGNED                  = "ROLE_ASSIGNED"
    ROLE_REVOKED                   = "ROLE_REVOKED"
    PERMISSION_OVERRIDE_CREATED    = "PERMISSION_OVERRIDE_CREATED"
    OTP_VERIFIED                   = "OTP_VERIFIED"
    LOGIN                          = "LOGIN"
    LOGOUT                         = "LOGOUT"
    TOKEN_REFRESH                  = "TOKEN_REFRESH"
    FAILED_LOGIN                   = "FAILED_LOGIN"

    # ── DPDP Act 2023 ─────────────────────────────────────────────────
    DATA_EXPORT                    = "DATA_EXPORT"
    RIGHT_TO_ERASURE_REQUEST       = "RIGHT_TO_ERASURE_REQUEST"
    BREACH_DETECTED                = "BREACH_DETECTED"

    # ── classification properties ─────────────────────────────────────
    @property
    def is_security_sensitive(self) -> bool:
        return self in {
            self.LOGIN, self.FAILED_LOGIN,
            self.ROLE_ASSIGNED, self.ROLE_REVOKED,
            self.PERMISSION_OVERRIDE_CREATED,
            self.DATA_EXPORT, self.BREACH_DETECTED,
            self.ALLERGY_OVERRIDE, self.EMERGENCY_WAIVER,
            self.EMERGENCY_UNCROSSMATCHED_ISSUE, self.MLC_ADDENDUM,
        }

    @property
    def is_medico_legal(self) -> bool:
        return self in {
            self.MLC_FLAGGED, self.MLC_ADDENDUM, self.POLICE_INTIMATED,
            self.AMA_DISCHARGE, self.INSTRUMENT_COUNT_MISMATCH,
            self.DEATH_CERTIFIED, self.BODY_RELEASED,
            self.EMERGENCY_WAIVER, self.EMERGENCY_UNCROSSMATCHED_ISSUE,
        }

    def __str__(self) -> str:
        return self.value