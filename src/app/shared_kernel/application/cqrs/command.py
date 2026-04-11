"""
command.py — Command base class.

@dataclass(slots=True, kw_only=True)

Commands represent intent to change state (CQRS write side).
One command → one CommandHandler.

Key fields:
  command_id  — idempotency key generated client-side.
                Same command_id applied twice produces the same result.
                Critical for offline sync replay (PRD §2.3) and webhook retries.
  issued_at   — client-side timestamp of when the user took the action.
  issued_by   — injected from JWT by FastAPI dependency; never from request body.
  hospital_id — injected from request context middleware; never from request body.

Subclasses::

    @dataclass(slots=True, kw_only=True)
    class BookAppointmentCommand(Command):
        patient_id:     uuid.UUID
        doctor_id:      uuid.UUID
        slot_datetime:  datetime
        fee_mode:       str
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone


def _utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)

def _nil_uuid() -> uuid.UUID:
    return uuid.UUID(int=0)


@dataclass(slots=True, kw_only=True)
class Command:
    """
    Base for all commands.

    ``issued_by`` and ``hospital_id`` are populated by the FastAPI
    dependency layer from the decoded JWT — never trusted from client input.
    """
    command_id:  uuid.UUID = field(default_factory=uuid.uuid4)
    issued_at:   datetime  = field(default_factory=_utc_now)
    issued_by:   uuid.UUID = field(default_factory=_nil_uuid)
    hospital_id: uuid.UUID = field(default_factory=_nil_uuid)

    @property
    def idempotency_key(self) -> str:
        """
        Deduplication key: ``CommandType:command_id``.

        Scoped to command type so two different command classes that
        happen to share a UUID (astronomically unlikely) don't collide.
        """
        return f"{type(self).__qualname__}:{self.command_id!s}"