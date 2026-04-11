"""
event_handler.py — EventHandler ABC.

Generic[TEvent].

Event handlers are the subscribers in the pub/sub model.
Each handler subscribes to ONE event type and performs a side effect.

Idempotency is MANDATORY — RabbitMQ delivers at-least-once.
Use ``event.event_id`` to detect and skip duplicates::

    async def handle(self, event: ConsultationSaved) -> None:
        if await self._repo.charge_exists(source_event_id=event.event_id):
            return  # already processed — safe to skip
        charge = ConsultationCharge.from_event(event)
        await self._repo.save(charge)

Handlers receive a fully-hydrated event object from the bus.
They do NOT pull events from aggregates — that is the command handler's job.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from shared_kernel.domain.primitives.base_domain_event import DomainEvent

TEvent = TypeVar("TEvent", bound=DomainEvent)


class EventHandler(ABC, Generic[TEvent]):
    """
    Abstract base for all domain event handlers.

    Must be idempotent.
    Must NOT raise on already-processed events (check first, return early).
    MAY raise on genuine processing failures (triggers retry / DLQ).
    """

    @abstractmethod
    async def handle(self, event: TEvent) -> None:
        """Process the event.  Called at-least-once by the message broker."""
        ...