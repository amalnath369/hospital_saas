"""
gender.py — Gender enum.

str mixin → serialises to plain string in JSON and PostgreSQL ENUM columns.
UNKNOWN covers unconscious Casualty arrivals (PRD §10.3).
"""
from __future__ import annotations
from enum import Enum


class Gender(str, Enum):
    """
    Patient gender as recorded at registration.

    UNKNOWN is used when the patient is unconscious on arrival and
    identity cannot be confirmed (PRD §10.3 rapid registration).
    """
    MALE    = "MALE"
    FEMALE  = "FEMALE"
    OTHER   = "OTHER"
    UNKNOWN = "UNKNOWN"

    @classmethod
    def from_str(cls, raw: str) -> "Gender":
        """
        Parse from common abbreviations and full words (case-insensitive).

        Accepts: M, F, Male, Female, Other, Unknown, Transgender, Non-Binary.
        """
        _MAP: dict[str, "Gender"] = {
            "m": cls.MALE, "male": cls.MALE,
            "f": cls.FEMALE, "female": cls.FEMALE,
            "o": cls.OTHER, "other": cls.OTHER,
            "transgender": cls.OTHER, "non-binary": cls.OTHER,
            "u": cls.UNKNOWN, "unknown": cls.UNKNOWN,
        }
        key = raw.strip().lower()
        if key not in _MAP:
            raise ValueError(
                f"{raw!r} is not a recognised gender value. "
                f"Accepted: {sorted(_MAP)}"
            )
        return _MAP[key]

    def display_label(self) -> str:
        return self.value.capitalize()

    def __str__(self) -> str:
        return self.value