"""
base_entity.py — Entity.  kw_only=True so subclasses can add required fields.
"""
from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass(eq=False, slots=True, kw_only=True)
class Entity:
    id: uuid.UUID = field(default_factory=uuid.uuid4)

    def __post_init__(self) -> None:
        if not isinstance(self.id, uuid.UUID):
            raise TypeError(f"Entity.id must be uuid.UUID, got {type(self.id).__name__!r}")

    def __eq__(self, other: Any) -> bool:
        if type(self) is not type(other): return NotImplemented
        return self.id == other.id

    def __hash__(self) -> int:
        return hash((type(self).__qualname__, self.id))

    def __repr__(self) -> str:
        return f"{type(self).__qualname__}(id={self.id!s})"