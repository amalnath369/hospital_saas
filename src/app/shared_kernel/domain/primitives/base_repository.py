"""
base_repository.py — Repository ABC.

Pure interface — no dataclass needed here (ABCs are not instantiated).
Generic over TAggregate so concrete repos are fully typed.
"""
from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from shared_kernel.domain.primitives.base_aggregate import AggregateRoot

TAggregate = TypeVar("TAggregate", bound=AggregateRoot)


class AbstractRepository(ABC, Generic[TAggregate]):
    """
    Collection-like persistence interface for an aggregate root.

    Rules:
      - get_by_id raises EntityNotFound; never returns None.
      - save handles both INSERT (new) and UPDATE (existing).
      - delete is SOFT only — sets deleted_at, never hard-deletes.
        (DPDP Act 2023: 7-year retention mandatory)
      - All queries are implicitly scoped to hospital_id via request context.
    """

    @abstractmethod
    async def get_by_id(self, aggregate_id: uuid.UUID) -> TAggregate:
        """
        Raises EntityNotFound if not found or belongs to a different hospital.
        Security: cross-tenant 404 is indistinguishable from not-found.
        """
        ...

    @abstractmethod
    async def save(self, aggregate: TAggregate) -> None:
        """
        INSERT or UPDATE.
        Increments aggregate.version after successful write.
        Raises AggregateVersionConflict on optimistic lock failure.
        Does NOT publish domain events — that is the command handler's job.
        """
        ...

    @abstractmethod
    async def delete(self, aggregate_id: uuid.UUID) -> None:
        """Soft-delete: sets deleted_at. Never hard-deletes."""
        ...