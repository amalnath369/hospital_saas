"""
address.py — Address value object.

@dataclass(frozen=True, slots=True, kw_only=True)

Indian postal address.  PIN code validated (6 digits, 1-9 leading).
line2 and landmark are optional (default "").
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

_PIN_RE = re.compile(r"^[1-9]\d{5}$")


def _require(val: str, name: str) -> str:
    v = val.strip()
    if not v:
        raise ValueError(f"Address.{name} is required and cannot be blank.")
    return v


@dataclass(frozen=True, slots=True, kw_only=True)
class Address:
    """
    Indian postal address.

    Usage::

        addr = Address(
            line1="22B, Baker Street",
            city="Thiruvananthapuram",
            state="Kerala",
            pincode="695001",
        )
        addr.full()
        # "22B, Baker Street, Thiruvananthapuram, Kerala - 695001"
    """
    line1:    str
    city:     str
    state:    str
    pincode:  str
    line2:    str = field(default="")
    landmark: str = field(default="")

    def __post_init__(self) -> None:
        object.__setattr__(self, "line1",    _require(self.line1,    "line1"))
        object.__setattr__(self, "city",     _require(self.city,     "city"))
        object.__setattr__(self, "state",    _require(self.state,    "state"))
        object.__setattr__(self, "line2",    self.line2.strip())
        object.__setattr__(self, "landmark", self.landmark.strip())

        if not _PIN_RE.match(self.pincode):
            raise ValueError(
                f"Address.pincode {self.pincode!r} is not a valid Indian PIN code. "
                "Expected 6 digits starting with 1–9."
            )

    def full(self) -> str:
        parts = [self.line1]
        if self.line2:    parts.append(self.line2)
        if self.landmark: parts.append(f"Near {self.landmark}")
        parts.append(self.city)
        parts.append(f"{self.state} - {self.pincode}")
        return ", ".join(parts)

    def __str__(self) -> str:  return self.full()
    def __repr__(self) -> str:
        return (
            f"Address(line1={self.line1!r}, city={self.city!r}, "
            f"state={self.state!r}, pincode={self.pincode!r})"
        )