import logging
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.event_bus import EventBus
from app.core.events import (
    SLABreachedEvent,
    TicketCreatedEvent,
    TicketStatusChangedEvent,
)
from app.modules.notifications.repository import NotificationRepository
from app.modules.notifications.schemas import NotificationRead

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, session: AsyncSession) -> None:
        self.repository = NotificationRepository(session)

    async def record(self, recipient_id: UUID, message: str) -> NotificationRead:
        logger.info("Notification for %s: %s", recipient_id, message)
        record = await self.repository.create(
            recipient_id=recipient_id,
            message=message,
            channel="console",
        )
        return NotificationRead.model_validate(record)

    async def handle_ticket_created(self, event: TicketCreatedEvent) -> None:
        await self.record(
            event.author_id, f"Ticket #{event.ticket_id} was created: {event.title}"
        )

    async def handle_status_changed(self, event: TicketStatusChangedEvent) -> None:
        await self.record(
            event.author_id,
            f"Ticket #{event.ticket_id} status changed from "
            f"{event.old_status} to {event.new_status}",
        )

    async def handle_sla_breached(self, event: SLABreachedEvent) -> None:
        await self.record(
            event.author_id, f"SLA breached for ticket #{event.ticket_id}"
        )

    async def list_for_recipient(self, recipient_id: UUID) -> list[NotificationRead]:
        records = await self.repository.list_for_recipient(recipient_id)
        return [NotificationRead.model_validate(record) for record in records]


async def build_event_handlers(
    session_factory: async_sessionmaker[AsyncSession], event_bus: EventBus
):
    async def create_handler(event: TicketCreatedEvent) -> None:
        from app.modules.sla.service import SLAService

        async with session_factory() as session:
            await SLAService(session, event_bus).handle_ticket_created(event)
        async with session_factory() as session:
            await NotificationService(session).handle_ticket_created(event)

    async def status_handler(event: TicketStatusChangedEvent) -> None:
        async with session_factory() as session:
            await NotificationService(session).handle_status_changed(event)

    async def sla_handler(event: SLABreachedEvent) -> None:
        async with session_factory() as session:
            await NotificationService(session).handle_sla_breached(event)

    return create_handler, status_handler, sla_handler
