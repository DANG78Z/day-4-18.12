from contextlib import asynccontextmanager
import logging
from typing import AsyncIterator

from fastapi import FastAPI

from app.core.database import SessionFactory, engine
from app.core.errors import register_error_handlers
from app.core.event_bus import EventBus
from app.core.models import Base
from app.core.events import (
    SLABreachedEvent,
    TicketCreatedEvent,
    TicketStatusChangedEvent,
)
from app.modules.notifications.models import NotificationLog
from app.modules.notifications.router import router as notifications_router
from app.modules.notifications.service import build_event_handlers
from app.modules.sla.models import SLARecord
from app.modules.sla.router import router as sla_router
from app.modules.tickets.models import Ticket, TicketComment
from app.modules.tickets.router import router as tickets_router
from app.modules.users.models import User
from app.modules.users.router import router as users_router

logging.basicConfig(level=logging.INFO)

_ = (User, Ticket, TicketComment, SLARecord, NotificationLog)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    event_bus: EventBus = app.state.event_bus
    created_handler, status_handler, sla_handler = await build_event_handlers(
        SessionFactory, event_bus
    )
    event_bus.subscribe(TicketCreatedEvent, created_handler)
    event_bus.subscribe(TicketStatusChangedEvent, status_handler)
    event_bus.subscribe(SLABreachedEvent, sla_handler)
    try:
        yield
    finally:
        await engine.dispose()


app = FastAPI(
    title="ServiceDesk Core",
    description="Модульная система управления заявками службы ИТ-поддержки",
    version="1.0.0",
    lifespan=lifespan,
)
app.state.event_bus = EventBus()
app.state.session_factory = SessionFactory
app.include_router(users_router)
app.include_router(tickets_router)
app.include_router(sla_router)
app.include_router(notifications_router)
register_error_handlers(app)


@app.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok"}
