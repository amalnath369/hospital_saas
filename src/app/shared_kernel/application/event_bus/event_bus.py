"""
event_bus.py — EventBus ABC.

Decouples bounded contexts.  When consultation saves, it publishes
ConsultationSaved.  Pharmacy, lab, billing, and notification each subscribe
and react — without consultation knowing they exist.

Delivery guarantee: RabbitMQ at-least-once.  All handlers must be idempotent.

Events are published AFTER the database transaction commits.
Calling publish() inside the UnitOfWork context is a bug —
rolled-back state changes would emit phantom events.

Concrete implementation: infrastructure/messaging/event_bus_impl.py
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Type

from shared_kernel.domain.primitives.base_domain_event import DomainEvent

if TYPE_CHECKING:
    from shared_kernel.application.event_bus.event_handler import EventHandler


class EventBus(ABC):
    """
    Publish-subscribe bus for domain events.

    All inter-module communication goes through here.
    Modules never import each other's application or infrastructure code.
    """

    @abstractmethod
    async def publish(self, event: DomainEvent) -> None:
        """
        Publish one domain event to all registered handlers.

        Must be called AFTER database commit, never inside a transaction.
        """
        ...

    @abstractmethod
    def subscribe(
        self,
        event_type: Type[DomainEvent],
        handler: "EventHandler",
    ) -> None:
        """
        Register a handler for an event type.

        Called once at application startup during dependency wiring.
        Not called at runtime.
        """
        ...