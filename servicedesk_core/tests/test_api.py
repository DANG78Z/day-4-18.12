from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

import httpx
import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.database import get_session
from app.core.events import SLABreachedEvent, TicketCreatedEvent, TicketStatusChangedEvent
from app.core.event_bus import EventBus
from app.core.models import Base
from app.main import app
from app.modules.notifications.models import NotificationLog
from app.modules.notifications.service import build_event_handlers
from app.modules.sla.models import SLARecord
from app.modules.tickets.models import Ticket, TicketComment
from app.modules.users.models import User


@pytest_asyncio.fixture
async def client(tmp_path: Path):
    database_path = tmp_path / "test.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{database_path}")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    event_bus = EventBus()
    create_handler, status_handler, sla_handler = await build_event_handlers(
        session_factory, event_bus
    )
    event_bus.subscribe(TicketCreatedEvent, create_handler)
    event_bus.subscribe(TicketStatusChangedEvent, status_handler)
    event_bus.subscribe(SLABreachedEvent, sla_handler)
    app.state.event_bus = event_bus
    app.state.session_factory = session_factory

    async def override_session():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as test_client:
        yield test_client, session_factory
    app.dependency_overrides.clear()
    await engine.dispose()


@pytest.mark.asyncio
async def test_register_create_high_ticket_and_automatic_sla_notification(client):
    test_client, session_factory = client
    registration = await test_client.post(
        "/auth/register",
        json={
            "email": "client@example.com",
            "password": "secure-password",
            "full_name": "Test Client",
        },
    )
    assert registration.status_code == 201
    token_response = await test_client.post(
        "/auth/login",
        json={"email": "client@example.com", "password": "secure-password"},
    )
    assert token_response.status_code == 200
    headers = {"Authorization": f"Bearer {token_response.json()['access_token']}"}

    response = await test_client.post(
        "/tickets",
        json={"title": "Cannot connect", "description": "VPN unavailable", "priority": "high"},
        headers=headers,
    )
    assert response.status_code == 201
    ticket = response.json()

    async with session_factory() as session:
        sla_result = await session.execute(
            select(SLARecord).where(SLARecord.ticket_id == UUID(ticket["id"]))
        )
        notification_result = await session.execute(
            select(NotificationLog).where(
                NotificationLog.recipient_id == UUID(registration.json()["id"])
            )
        )
        sla = sla_result.scalar_one_or_none()
        notification = notification_result.scalar_one_or_none()
    assert sla is not None
    deadline = sla.deadline_at
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=timezone.utc)
    assert abs((deadline - datetime.now(timezone.utc)).total_seconds() - 7200) < 60
    assert notification is not None
    assert notification.recipient_id == UUID(registration.json()["id"])
    assert notification.channel == "console"


@pytest.mark.asyncio
async def test_validation_and_role_errors_use_standard_json(client):
    test_client, _ = client
    invalid = await test_client.post("/auth/register", json={"email": "bad"})
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == 422

    await test_client.post(
        "/auth/register",
        json={
            "email": "client@example.com",
            "password": "secure-password",
            "full_name": "Test Client",
        },
    )
    token = (
        await test_client.post(
            "/auth/login",
            json={"email": "client@example.com", "password": "secure-password"},
        )
    ).json()["access_token"]
    denied = await test_client.post(
        "/sla/check-overdue", headers={"Authorization": f"Bearer {token}"}
    )
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == 403
