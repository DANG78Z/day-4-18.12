from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.modules.notifications.service import NotificationService


@pytest.mark.asyncio
async def test_record_persists_console_notification():
    service = NotificationService(MagicMock())
    recipient_id = uuid4()
    record = SimpleNamespace(
        id=uuid4(),
        recipient_id=recipient_id,
        message="Ticket created",
        channel="console",
        sent_at=datetime.now(timezone.utc),
    )
    captured = {}

    async def create(**values):
        captured.update(values)
        return record

    service.repository.create = create
    result = await service.record(recipient_id, "Ticket created")

    assert captured == {
        "recipient_id": recipient_id,
        "message": "Ticket created",
        "channel": "console",
    }
    assert result.recipient_id == recipient_id
