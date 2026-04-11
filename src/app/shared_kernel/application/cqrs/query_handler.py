"""
query_handler.py — QueryHandler ABC.

Generic[TQuery, TResult].

Query handlers return DTOs — never domain aggregates.
They are read-only by contract; calling save() or publish() in a
query handler is a bug.

Role-scoped reads (PRD §15.1):
  Handlers receive ``query.requested_by`` and ``query.hospital_id``
  and enforce data scoping internally:
    DOCTOR   → own patient data only
    FINANCE  → revenue figures, NOT patient names or diagnoses

Usage::

    class GetDoctorQueueHandler(
        QueryHandler[GetDoctorQueueQuery, DoctorQueueResponse]
    ):
        def __init__(self, queue_store: QueueStore) -> None:
            self._store = queue_store

        async def handle(self, query: GetDoctorQueueQuery) -> DoctorQueueResponse:
            patients = await self._store.get_waiting(
                doctor_id=query.doctor_id,
                hospital_id=query.hospital_id,
            )
            return DoctorQueueResponse(patients=patients)
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from shared_kernel.application.cqrs.query import Query

TQuery  = TypeVar("TQuery",  bound=Query)
TResult = TypeVar("TResult")


class QueryHandler(ABC, Generic[TQuery, TResult]):
    """Abstract base for all query handlers."""

    @abstractmethod
    async def handle(self, query: TQuery) -> TResult:
        """Execute the query and return a DTO."""
        ...