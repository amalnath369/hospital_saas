"""
base_aggregate.py — AggregateRoot.

kw_only=True on both Entity and AggregateRoot so fields with defaults
(id, version, _events) can coexist with fields without defaults in subclasses.
"""
from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from shared_kernel.domain.primitives.base_entity import Entity

if TYPE_CHECKING:
    from shared_kernel.domain.primitives.base_domain_event import DomainEvent


@dataclass(eq=False, slots=True, kw_only=True)
class AggregateRoot(Entity):
    version: int = field(default=0)
    _events: list["DomainEvent"] = field(
        default_factory=list, init=False, repr=False, compare=False
    )

    def register_event(self, event: "DomainEvent") -> None:
        self._events.append(event)

    def pull_events(self) -> list["DomainEvent"]:
        pending = list(self._events)
        self._events.clear()
        return pending

    def has_pending_events(self) -> bool:
        return bool(self._events)

    def _increment_version(self) -> None:
        object.__setattr__(self, "version", self.version + 1)