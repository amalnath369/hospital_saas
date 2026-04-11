"""
unit_of_work.py — UnitOfWork ABC.

Manages the database transaction boundary for command handlers.
All repository operations within one command handler must either
ALL commit or ALL roll back.

Pattern::

    async def handle(self, command: SaveConsultationCommand) -> uuid.UUID:
        async with self._uow:
            consultation = Consultation.create(...)
            await self._consultation_repo.save(consultation)
            await self._lab_repo.save(lab_order)
            await self._uow.commit()          # explicit commit

        # Outside transaction — safe to publish events
        for event in consultation.pull_events():
            await self._event_bus.publish(event)

        return consultation.id

__aexit__ auto-rolls back if:
  - commit() was not called
  - any exception occurred inside the block

This prevents partial commits from forgotten commit() calls.

Concrete implementation: infrastructure/unit_of_work_impl.py
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from types import TracebackType
from typing import Type


class UnitOfWork(ABC):
    """
    Transactional boundary.  Used as an async context manager.

    commit() must be called explicitly — __aexit__ rolls back otherwise.
    """

    @abstractmethod
    async def commit(self) -> None:
        """
        Commit the transaction.

        Raises:
            AggregateVersionConflict: optimistic lock failure
            Any DB constraint violation also surfaces here.
        """
        ...

    @abstractmethod
    async def rollback(self) -> None:
        """Roll back the transaction."""
        ...

    async def __aenter__(self) -> "UnitOfWork":
        return self

    async def __aexit__(
        self,
        exc_type: Type[BaseException] | None,
        exc_val:  BaseException | None,
        exc_tb:   TracebackType | None,
    ) -> bool:
        """Always roll back — commit() must be explicit."""
        await self.rollback()
        return False  # never suppress exceptions