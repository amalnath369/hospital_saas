"""
pagination.py — PageRequest and PageResponse.

@dataclass(frozen=True, slots=True, kw_only=True) for both.

Every list endpoint is paginated.  Max page size 200 prevents
accidental full-table scans through the API.

PageResponse[T] is generic — works for any DTO type.

Usage::

    # In query dataclass:
    @dataclass(slots=True, kw_only=True)
    class GetPatientAuditTrailQuery(Query):
        patient_id: uuid.UUID
        page:       PageRequest = field(default_factory=PageRequest.first)

    # In query handler:
    entries = await repo.list(
        patient_id=query.patient_id,
        limit=query.page.limit,
        offset=query.page.offset,
    )
    total = await repo.count(patient_id=query.patient_id)
    return PageResponse.of(items=entries, page_request=query.page, total_count=total)

    # FastAPI serialises PageResponse to:
    {
        "items": [...],
        "page": 1, "page_size": 20,
        "total_count": 347, "total_pages": 18,
        "has_next": true, "has_previous": false
    }
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Generic, List, TypeVar

T = TypeVar("T")

_MIN_SIZE     = 1
_MAX_SIZE     = 200
_DEFAULT_SIZE = 20


@dataclass(frozen=True, slots=True, kw_only=True)
class PageRequest:
    """
    Pagination parameters.  1-based page numbering.

    ``sort_by`` is a field name string validated by the query handler
    against an allowlist — prevents SQL injection via sort column.
    ``sort_order`` is ``"asc"`` or ``"desc"``.
    """
    page:       int = field(default=1)
    page_size:  int = field(default=_DEFAULT_SIZE)
    sort_by:    str = field(default="created_at")
    sort_order: str = field(default="desc")

    def __post_init__(self) -> None:
        if self.page < 1:
            raise ValueError(f"page must be ≥ 1, got {self.page}.")
        if not (_MIN_SIZE <= self.page_size <= _MAX_SIZE):
            raise ValueError(
                f"page_size must be {_MIN_SIZE}–{_MAX_SIZE}, got {self.page_size}."
            )
        if self.sort_order not in ("asc", "desc"):
            raise ValueError(
                f"sort_order must be 'asc' or 'desc', got {self.sort_order!r}."
            )

    @property
    def offset(self) -> int:
        """SQL OFFSET value."""
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        """SQL LIMIT value (alias for page_size)."""
        return self.page_size

    # ── factories ──────────────────────────────────────────────────────
    @classmethod
    def first(cls, size: int = _DEFAULT_SIZE) -> "PageRequest":
        return cls(page=1, page_size=size)

    @classmethod
    def of(cls, page: int, size: int) -> "PageRequest":
        return cls(page=page, page_size=size)


@dataclass(frozen=True, slots=True, kw_only=True)
class PageResponse(Generic[T]):
    """
    Paginated response.

    ``total_count`` is the count of ALL matching records (not just this page)
    so the client can render a paginator.
    """
    items:       List[T]
    page:        int
    page_size:   int
    total_count: int

    @property
    def total_pages(self) -> int:
        if self.total_count == 0: return 0
        return (self.total_count + self.page_size - 1) // self.page_size

    @property
    def has_next(self) -> bool:
        return self.page < self.total_pages

    @property
    def has_previous(self) -> bool:
        return self.page > 1

    @property
    def is_empty(self) -> bool:
        return len(self.items) == 0

    # ── factories ──────────────────────────────────────────────────────
    @classmethod
    def of(
        cls,
        items:        List[T],
        page_request: PageRequest,
        total_count:  int,
    ) -> "PageResponse[T]":
        return cls(
            items=items,
            page=page_request.page,
            page_size=page_request.page_size,
            total_count=total_count,
        )

    @classmethod
    def empty(cls, page_request: PageRequest) -> "PageResponse[T]":
        return cls(items=[], page=page_request.page,
                   page_size=page_request.page_size, total_count=0)

    def __repr__(self) -> str:
        return (
            f"PageResponse(page={self.page}/{self.total_pages}, "
            f"items={len(self.items)}, total={self.total_count})"
        )