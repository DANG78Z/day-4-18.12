from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.core.event_bus import EventBus
from app.core.events import TicketCreatedEvent
from app.modules.tickets.schemas import TicketCreate, TicketPriority
from app.modules.tickets.service import TicketService
from app.modules.users.schemas import UserRead, UserRole


@pytest.mark.asyncio
async def test_create_ticket_publishes_domain_event():
    event_bus = EventBus()
    captured = []
    event_bus.subscribe(TicketCreatedEvent, captured.append)
    service = TicketService(
        MagicMock(), event_bus, SimpleNamespace()
    )
    created_at = datetime.now(timezone.utc)
    ticket = SimpleNamespace(
        id=uuid4(),
        title="Issue",
        description="Description",
        priority="high",
        status="new",
        author_id=uuid4(),
        assignee_id=None,
        created_at=created_at,
    )

    async def create(**values):
        assert values["status"] == "new"
        return ticket

    service.repository.create = create
    author = UserRead(
        id=ticket.author_id,
        email="client@example.com",
        full_name="Client",
        role=UserRole.CLIENT,
        is_active=True,
    )

    result = await service.create_ticket(
        TicketCreate(title="Issue", description="Description", priority=TicketPriority.HIGH),
        author,
    )

    assert result.id == ticket.id
    assert len(captured) == 1
    assert captured[0].ticket_id == ticket.id
    assert captured[0].priority == "high"
