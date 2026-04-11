"""
phone_number.py — PhoneNumber value object.

@dataclass(frozen=True, slots=True, kw_only=True)

Indian mobile numbers only.  Stored in canonical 10-digit form.
masked() for DPDP/patient-card display (PRD §3.2).
e164 property for SMS/WhatsApp gateway.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

_MOBILE_RE = re.compile(r"^[6-9]\d{9}$")
_STRIP_RE  = re.compile(r"[\s\-\.\(\)]")


def _national(raw: str) -> str:
    """Strip formatting and country code; return bare 10 digits."""
    s = _STRIP_RE.sub("", raw)
    if s.startswith("+91"):   s = s[3:]
    elif s.startswith("0091"): s = s[4:]
    elif len(s) == 12 and s.startswith("91") and s[2] in "6789":
        s = s[2:]
    return s


@dataclass(frozen=True, slots=True, kw_only=True)
class PhoneNumber:
    """
    A validated Indian mobile phone number in canonical 10-digit form.

    Usage::

        ph = PhoneNumber.of("+91 98765 43210")
        ph.national   # "9876543210"
        ph.e164       # "+919876543210"
        ph.masked()   # "XXXXXX3210"
    """
    _national_number: str = field()   # 10 digits, e.g. "9876543210"

    def __post_init__(self) -> None:
        if not self._national_number or not self._national_number.strip():
            raise ValueError("PhoneNumber cannot be empty.")
        if not _MOBILE_RE.match(self._national_number):
            raise ValueError(
                f"{self._national_number!r} is not a valid Indian mobile number. "
                "Expected 10 digits starting with 6–9."
            )

    # ── factory ────────────────────────────────────────────────────────
    @classmethod
    def of(cls, raw: str) -> "PhoneNumber":
        if not raw or not raw.strip():
            raise ValueError("PhoneNumber cannot be empty.")
        return cls(_national_number=_national(raw))

    # ── properties ─────────────────────────────────────────────────────
    @property
    def national(self) -> str:
        return self._national_number

    @property
    def e164(self) -> str:
        return f"+91{self._national_number}"

    def masked(self) -> str:
        """``'XXXXXX3210'`` — last 4 digits visible (PRD §3.2)."""
        return "X" * 6 + self._national_number[-4:]

    def __str__(self) -> str:  return self._national_number
    def __repr__(self) -> str: return f"PhoneNumber({self._national_number!r})"
    def __hash__(self) -> int:  return hash(self._national_number)
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, PhoneNumber): return NotImplemented
        return self._national_number == other._national_number