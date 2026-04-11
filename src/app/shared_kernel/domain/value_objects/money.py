"""
money.py — Money value object.

@dataclass(frozen=True, slots=True, kw_only=True)

Rules:
  - INR only. No multi-currency.
  - Cannot be negative. Refunds are separate credit transactions.
  - All arithmetic returns a new Money instance.
  - Rejects float — float precision causes accounting errors.
  - Rounded to 2 dp with ROUND_HALF_UP (standard accounting).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Union

_TWO_DP = Decimal("0.01")
_ZERO   = Decimal("0.00")
_INR    = "INR"


def _to_decimal(v: Union[int, str, Decimal]) -> Decimal:
    if isinstance(v, float):
        if math.isnan(v) or math.isinf(v):
            raise ValueError(f"Cannot construct Money from float {v!r}")
        raise TypeError(
            "Pass Decimal or str, not float — float precision causes accounting errors. "
            "Use Decimal('123.45') or '123.45'."
        )
    try:
        return Decimal(str(v)).quantize(_TWO_DP, rounding=ROUND_HALF_UP)
    except InvalidOperation as exc:
        raise ValueError(f"Cannot convert {v!r} to Decimal: {exc}") from exc


@dataclass(frozen=True, slots=True, kw_only=True)
class Money:
    """
    Monetary amount in Indian Rupees.

    Construct via::

        Money(amount=Decimal("500"))
        Money.of(999)           # int / str / Decimal
        Money.zero()

    Arithmetic::

        fee + gst               # Money
        total - discount        # Money  (raises if result < 0)
        price * 3               # Money
        total / 4               # Money
    """
    amount:   Decimal
    currency: str = field(default=_INR)

    def __post_init__(self) -> None:
        # coerce and validate amount
        object.__setattr__(self, "amount", _to_decimal(self.amount))
        if self.currency != _INR:
            raise ValueError(
                f"Only INR supported. Got {self.currency!r}. "
                "Multi-currency is out of scope."
            )
        if self.amount < _ZERO:
            raise ValueError(
                f"Money cannot be negative (got {self.amount}). "
                "Model refunds as separate credit transactions."
            )

    # ── factories ──────────────────────────────────────────────────────
    @classmethod
    def zero(cls) -> "Money":
        return cls(amount=Decimal("0.00"))

    @classmethod
    def of(cls, value: Union[int, str, Decimal]) -> "Money":
        """Money.of(500) / Money.of('1499.50') / Money.of(Decimal('0.99'))"""
        return cls(amount=_to_decimal(value))

    # ── arithmetic ─────────────────────────────────────────────────────
    def __add__(self, other: "Money") -> "Money":
        self._assert_same_currency(other)
        return Money(amount=self.amount + other.amount)

    def __sub__(self, other: "Money") -> "Money":
        self._assert_same_currency(other)
        result = self.amount - other.amount
        if result < _ZERO:
            raise ValueError(
                f"Subtraction would produce negative Money "
                f"({self.amount} - {other.amount} = {result})."
            )
        return Money(amount=result)

    def __mul__(self, factor: Union[int, Decimal]) -> "Money":
        if isinstance(factor, float):
            raise TypeError("Multiply Money by Decimal or int, never float.")
        result = (self.amount * Decimal(str(factor))).quantize(
            _TWO_DP, rounding=ROUND_HALF_UP
        )
        if result < _ZERO:
            raise ValueError("Money multiplication cannot produce a negative result.")
        return Money(amount=result)

    def __truediv__(self, divisor: Union[int, Decimal]) -> "Money":
        if isinstance(divisor, float):
            raise TypeError("Divide Money by Decimal or int, never float.")
        d = Decimal(str(divisor))
        if d == _ZERO:
            raise ZeroDivisionError("Cannot divide Money by zero.")
        return Money(
            amount=(self.amount / d).quantize(_TWO_DP, rounding=ROUND_HALF_UP)
        )

    # ── comparison ─────────────────────────────────────────────────────
    def __lt__(self, other: "Money") -> bool:
        self._assert_same_currency(other); return self.amount < other.amount

    def __le__(self, other: "Money") -> bool:
        self._assert_same_currency(other); return self.amount <= other.amount

    def __gt__(self, other: "Money") -> bool:
        self._assert_same_currency(other); return self.amount > other.amount

    def __ge__(self, other: "Money") -> bool:
        self._assert_same_currency(other); return self.amount >= other.amount

    # ── queries ────────────────────────────────────────────────────────
    def is_zero(self) -> bool:     return self.amount == _ZERO
    def is_positive(self) -> bool: return self.amount > _ZERO

    # ── display ────────────────────────────────────────────────────────
    def format_inr(self) -> str:
        return f"₹{self.amount:,.2f}"

    def __str__(self) -> str:  return self.format_inr()
    def __repr__(self) -> str: return f"Money(amount={self.amount!r})"

    # ── internal ───────────────────────────────────────────────────────
    def _assert_same_currency(self, other: "Money") -> None:
        if self.currency != other.currency:
            raise ValueError(
                f"Currency mismatch: {self.currency!r} vs {other.currency!r}"
            )