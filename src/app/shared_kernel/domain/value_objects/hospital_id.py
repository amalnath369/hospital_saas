"""
hospital_id.py — HospitalID value object.

frozen=True, slots=True, kw_only=True.

Type-safe tenant key.  Wrapping UUID in a named type means the type
checker catches ``admit_patient(hospital_id=doctor_id)`` at analysis time.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True, kw_only=True)
class HospitalID:
    """
    Unique identifier for a hospital tenant.

    Usage::

        hid = HospitalID(value=uuid.uuid4())
        HospitalID.new()               # convenience factory
        HospitalID.from_str("ab12...") # parse from string

        hid.hosp4   # "AB12"  — first 4 hex chars, for UHID prefix (PRD §3.1)
    """
    value: uuid.UUID

    def __post_init__(self) -> None:
        if not isinstance(self.value, uuid.UUID):
            raise TypeError(
                f"HospitalID.value must be uuid.UUID, got {type(self.value).__name__!r}"
            )
        if self.value.int == 0:
            raise ValueError("HospitalID cannot be a nil UUID.")

    # ── factories ──────────────────────────────────────────────────────
    @classmethod
    def new(cls) -> "HospitalID":
        return cls(value=uuid.uuid4())

    @classmethod
    def from_str(cls, raw: str) -> "HospitalID":
        try:
            return cls(value=uuid.UUID(raw))
        except ValueError as exc:
            raise ValueError(f"Invalid HospitalID string: {raw!r}") from exc

    # ── UHID prefix (PRD §3.1: UHID-{{HOSP4}}-{{UUID8}}) ──────────────
    @property
    def hosp4(self) -> str:
        return self.value.hex[:4].upper()

    def __str__(self) -> str:
        return str(self.value)

    def __repr__(self) -> str:
        return f"HospitalID(value={self.value!s})"