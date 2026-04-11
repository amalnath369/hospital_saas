"""
blood_group.py — BloodGroup value object.

@dataclass(frozen=True, slots=True, kw_only=True)

ABO + Rh system, 8 groups.  Compatibility matrix encodes WHO guidelines.
Business logic (can_donate_to, compatible_donors) lives here — not in the DB.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import FrozenSet

_VALID: frozenset[str] = frozenset({"A+","A-","B+","B-","O+","O-","AB+","AB-"})

# WHO ABO+Rh compatibility: recipient → compatible donor groups
_COMPAT: dict[str, frozenset[str]] = {
    "A+":  frozenset({"A+","A-","O+","O-"}),
    "A-":  frozenset({"A-","O-"}),
    "B+":  frozenset({"B+","B-","O+","O-"}),
    "B-":  frozenset({"B-","O-"}),
    "O+":  frozenset({"O+","O-"}),
    "O-":  frozenset({"O-"}),
    "AB+": frozenset({"A+","A-","B+","B-","O+","O-","AB+","AB-"}),
    "AB-": frozenset({"A-","B-","O-","AB-"}),
}

_NORMALISE = re.compile(r"[\s\-]")


def _canonical(raw: str) -> str:
    s = raw.strip().upper()
    s = s.replace("POSITIVE","+" ).replace("POS","+")
    s = s.replace("NEGATIVE","-" ).replace("NEG","-")
    return re.sub(r"\s+", "", s)


@dataclass(frozen=True, slots=True, kw_only=True)
class BloodGroup:
    """
    One of the 8 standard ABO+Rh blood groups, stored in canonical form.

    Usage::

        bg = BloodGroup(value="B+")
        BloodGroup.from_str("b positive")   # → BloodGroup(value="B+")

        bg.compatible_donors()              # frozenset of BloodGroup
        donor.can_donate_to(recipient)      # bool
        bg.is_universal_donor()             # O- → True
        bg.is_universal_recipient()         # AB+ → True
    """
    value: str  # canonical: "A+", "AB-", etc.

    def __post_init__(self) -> None:
        canonical = _canonical(self.value)
        if canonical not in _VALID:
            raise ValueError(
                f"{self.value!r} is not a valid blood group. "
                f"Valid: {sorted(_VALID)}"
            )
        object.__setattr__(self, "value", canonical)

    # ── factories ──────────────────────────────────────────────────────
    @classmethod
    def from_str(cls, raw: str) -> "BloodGroup":
        return cls(value=_canonical(raw))

    # ── compatibility ──────────────────────────────────────────────────
    def compatible_donors(self) -> FrozenSet["BloodGroup"]:
        """All groups that can safely donate to this patient."""
        return frozenset(BloodGroup(value=g) for g in _COMPAT[self.value])

    def can_donate_to(self, recipient: "BloodGroup") -> bool:
        """True if this group can be safely transfused to recipient."""
        return self in recipient.compatible_donors()

    def is_universal_donor(self) -> bool:    return self.value == "O-"
    def is_universal_recipient(self) -> bool: return self.value == "AB+"
    def is_rh_positive(self) -> bool:        return self.value.endswith("+")
    def is_rh_negative(self) -> bool:        return self.value.endswith("-")

    def long_form(self) -> str:
        abo = self.value.rstrip("+-")
        rh  = "Positive" if self.is_rh_positive() else "Negative"
        return f"{abo} {rh}"

    def __str__(self) -> str:  return self.value
    def __repr__(self) -> str: return f"BloodGroup(value={self.value!r})"