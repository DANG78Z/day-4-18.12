from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True)
class TicketCreatedEvent:
    ticket_id: UUID
    title: str
    priority: str
    author_id: UUID
    created_at: datetime


@dataclass(frozen=True)
class TicketStatusChangedEvent:
    ticket_id: UUID
    title: str
    old_status: str
    new_status: str
    author_id: UUID


@dataclass(frozen=True)
class SLABreachedEvent:
    ticket_id: UUID
    author_id: UUID
    deadline_at: datetime

