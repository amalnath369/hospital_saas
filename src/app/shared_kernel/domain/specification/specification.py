"""
specification.py — Specification pattern.

Composable business rule objects.  Used throughout HMS for eligibility
and validation rules that would otherwise scatter if/else logic:

  - StepDownReadySpecification (ICU)
  - DonorEligibilitySpecification (blood bank)
  - DischargeReadySpecification (IPD)
  - PreOpReadySpecification (OT)

Composite specs (And, Or, Not) are @dataclass(frozen=True, slots=True)
so they are cheap to create and safe to pass around.

Usage::

    class PatientFasted(Specification[Patient]):
        def is_satisfied_by(self, candidate: Patient) -> bool:
            return candidate.npo_confirmed

    class ConsentSigned(Specification[Patient]):
        def is_satisfied_by(self, candidate: Patient) -> bool:
            return candidate.surgical_consent_signed

    ready = PatientFasted() & ConsentSigned()
    if not ready.is_satisfied_by(patient):
        raise PreOpChecklistIncomplete(...)
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")


class Specification(ABC, Generic[T]):
    """Abstract predicate over a domain object."""

    @abstractmethod
    def is_satisfied_by(self, candidate: T) -> bool:
        """Return True iff candidate satisfies this specification."""
        ...

    # ── combinators ───────────────────────────────────────────────────
    def and_(self, other: "Specification[T]") -> "AndSpecification[T]":
        return AndSpecification(left=self, right=other)

    def or_(self, other: "Specification[T]") -> "OrSpecification[T]":
        return OrSpecification(left=self, right=other)

    def not_(self) -> "NotSpecification[T]":
        return NotSpecification(spec=self)

    # ── operator aliases ──────────────────────────────────────────────
    def __and__(self, other: "Specification[T]") -> "AndSpecification[T]":
        return self.and_(other)

    def __or__(self, other: "Specification[T]") -> "OrSpecification[T]":
        return self.or_(other)

    def __invert__(self) -> "NotSpecification[T]":
        return self.not_()


@dataclass(frozen=True, slots=True)
class AndSpecification(Specification[T]):
    """Both left AND right must be satisfied."""
    left:  Specification[T]
    right: Specification[T]

    def is_satisfied_by(self, candidate: T) -> bool:
        return self.left.is_satisfied_by(candidate) and self.right.is_satisfied_by(candidate)

    def __repr__(self) -> str:
        return f"({self.left!r} AND {self.right!r})"


@dataclass(frozen=True, slots=True)
class OrSpecification(Specification[T]):
    """At least one of left OR right must be satisfied."""
    left:  Specification[T]
    right: Specification[T]

    def is_satisfied_by(self, candidate: T) -> bool:
        return self.left.is_satisfied_by(candidate) or self.right.is_satisfied_by(candidate)

    def __repr__(self) -> str:
        return f"({self.left!r} OR {self.right!r})"


@dataclass(frozen=True, slots=True)
class NotSpecification(Specification[T]):
    """The wrapped specification must NOT be satisfied."""
    spec: Specification[T]

    def is_satisfied_by(self, candidate: T) -> bool:
        return not self.spec.is_satisfied_by(candidate)

    def __repr__(self) -> str:
        return f"(NOT {self.spec!r})"


# ── test utilities ────────────────────────────────────────────────────────────

class AlwaysTrue(Specification[T]):
    """Tautology — always satisfied.  Neutral element for AND compositions."""
    def is_satisfied_by(self, candidate: T) -> bool: return True
    def __repr__(self) -> str: return "AlwaysTrue"


class AlwaysFalse(Specification[T]):
    """Contradiction — never satisfied.  Neutral element for OR compositions."""
    def is_satisfied_by(self, candidate: T) -> bool: return False
    def __repr__(self) -> str: return "AlwaysFalse"