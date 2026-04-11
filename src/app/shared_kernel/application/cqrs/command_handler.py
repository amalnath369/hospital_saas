"""
command_handler.py — CommandHandler ABC.

Generic[TCommand, TResult]:
  TCommand — the specific Command subclass this handler processes
  TResult  — what the handler returns (usually a UUID or a small DTO)

One handler class per command type.

Contract:
  1. Validate (domain + application rules)
  2. Load aggregate(s) via repository
  3. Call domain methods on the aggregate
  4. Save via repository (inside UnitOfWork)
  5. Commit UnitOfWork
  6. Pull and publish domain events (AFTER commit — not inside transaction)
  7. Return result

Usage::

    class BookAppointmentHandler(
        CommandHandler[BookAppointmentCommand, uuid.UUID]
    ):
        def __init__(
            self,
            repo:      AbstractAppointmentRepository,
            event_bus: EventBus,
            uow:       UnitOfWork,
        ) -> None:
            self._repo      = repo
            self._event_bus = event_bus
            self._uow       = uow

        async def handle(self, command: BookAppointmentCommand) -> uuid.UUID:
            async with self._uow:
                appt = Appointment.book(...)
                await self._repo.save(appt)
                await self._uow.commit()
            for event in appt.pull_events():
                await self._event_bus.publish(event)
            return appt.id
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from shared_kernel.application.cqrs.command import Command

TCommand = TypeVar("TCommand", bound=Command)
TResult  = TypeVar("TResult")


class CommandHandler(ABC, Generic[TCommand, TResult]):
    """Abstract base for all command handlers."""

    @abstractmethod
    async def handle(self, command: TCommand) -> TResult:
        """Execute the command and return the result."""
        ...