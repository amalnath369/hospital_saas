"""
query.py — Query base class.

@dataclass(slots=True, kw_only=True)

Queries request information without changing state (CQRS read side).
One query → one QueryHandler.

Handlers MUST NOT:
  - call repo.save()
  - publish domain events
  - mutate any aggregate

``query_id`` is used for distributed tracing: correlate FastAPI request
logs with PostgreSQL query logs and Redis cache logs for one operation.

Subclasses::

    @dataclass(slots=True, kw_only=True)
    class GetDoctorQueueQuery(Query):
        doctor_id: uuid.UUID
        date:      date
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
class Query:
    """
    Base for all queries.

    ``requested_by`` and ``hospital_id`` are populated from the JWT
    by the FastAPI dependency — never from client input.
    """
    query_id:     uuid.UUID = field(default_factory=uuid.uuid4)
    requested_at: datetime  = field(default_factory=_utc_now)
    requested_by: uuid.UUID = field(default_factory=_nil_uuid)
    hospital_id:  uuid.UUID = field(default_factory=_nil_uuid)

    @property
    def trace_id(self) -> str:
        """Short ID for log correlation — first 8 hex chars of query_id."""
        return self.query_id.hex[:8]