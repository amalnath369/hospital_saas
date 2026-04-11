"""
date_of_birth.py — DateOfBirth value object.

@dataclass(frozen=True, slots=True, kw_only=True)

Clinical methods:
  age_in_years()  — for adults (prescription header, consultation screen)
  age_in_months() — for infants < 24 months (paediatric dosing)
  age_in_days()   — for neonates ≤ 28 days
  is_minor()      — < 18 yr (consent, PCPNDT, safeguarding)
  display_age()   — adapts unit to life stage: "12 days" / "7 months" / "45 years"
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date


@dataclass(frozen=True, slots=True, kw_only=True)
class DateOfBirth:
    """
    Patient date of birth.  No time component — delivery time lives in
    the labour record, not the patient profile.

    Usage::

        dob = DateOfBirth(value=date(1985, 6, 15))
        DateOfBirth.from_iso("1985-06-15")

        dob.age_in_years()    # 39
        dob.display_age()     # "39 years"
        dob.is_minor()        # False
    """
    value: date

    def __post_init__(self) -> None:
        if not isinstance(self.value, date):
            raise TypeError(
                f"DateOfBirth.value must be datetime.date, "
                f"got {type(self.value).__name__!r}"
            )
        today = date.today()
        if self.value > today:
            raise ValueError(
                f"Date of birth {self.value.isoformat()} is in the future."
            )
        if (today - self.value).days > 150 * 365:
            raise ValueError(
                f"Date of birth {self.value.isoformat()} implies age > 150 years. "
                "Likely a data-entry error."
            )

    # ── factories ──────────────────────────────────────────────────────
    @classmethod
    def from_iso(cls, iso: str) -> "DateOfBirth":
        try:
            return cls(value=date.fromisoformat(iso))
        except ValueError as exc:
            raise ValueError(
                f"Invalid date of birth {iso!r}. Expected YYYY-MM-DD."
            ) from exc

    # ── age calculations ───────────────────────────────────────────────
    def age_in_years(self, ref: date | None = None) -> int:
        r = ref or date.today()
        y = r.year - self.value.year
        if (r.month, r.day) < (self.value.month, self.value.day):
            y -= 1
        return max(y, 0)

    def age_in_months(self, ref: date | None = None) -> int:
        r = ref or date.today()
        m = (r.year - self.value.year) * 12 + (r.month - self.value.month)
        if r.day < self.value.day:
            m -= 1
        return max(m, 0)

    def age_in_days(self, ref: date | None = None) -> int:
        return ((ref or date.today()) - self.value).days

    # ── clinical classification ────────────────────────────────────────
    def is_minor(self,   ref: date | None = None) -> bool: return self.age_in_years(ref) < 18
    def is_neonate(self, ref: date | None = None) -> bool: return self.age_in_days(ref)  <= 28
    def is_infant(self,  ref: date | None = None) -> bool: return self.age_in_months(ref) < 12
    def is_elderly(self, ref: date | None = None) -> bool: return self.age_in_years(ref) >= 60

    def display_age(self, ref: date | None = None) -> str:
        d = self.age_in_days(ref)
        if d <= 28:
            return f"{d} day{'s' if d != 1 else ''}"
        m = self.age_in_months(ref)
        if m < 24:
            return f"{m} month{'s' if m != 1 else ''}"
        y = self.age_in_years(ref)
        return f"{y} year{'s' if y != 1 else ''}"

    def __str__(self) -> str:  return self.value.isoformat()
    def __repr__(self) -> str: return f"DateOfBirth(value={self.value.isoformat()!r})"