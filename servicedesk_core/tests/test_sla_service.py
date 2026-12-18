from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from app.core.events import TicketCreatedEvent
from app.modules.sla.service import SLAService


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("priority", "hours"), [("high", 2), ("medium", 8), ("low", 24)]
)
async def test_ticket_creation_sets_priority_deadline(priority, hours):
    created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    session = MagicMock()
    service = SLAService(session, MagicMock())
    service.repository.get_by_ticket = AsyncMock(return_value=None)
    service.repository.create = AsyncMock(return_value=MagicMock(
        id=uuid4(),
        ticket_id=uuid4(),
        deadline_at=created_at + timedelta(hours=hours),
        is_breached=False,
    ))
    event = TicketCreatedEvent(uuid4(), "Issue", priority, uuid4(), created_at)

    record = await service.handle_ticket_created(event)

    assert record.deadline_at == created_at + timedelta(hours=hours)
    service.repository.create.assert_awaited_once_with(
        event.ticket_id, created_at + timedelta(hours=hours)
    )
