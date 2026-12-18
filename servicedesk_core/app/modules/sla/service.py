from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.event_bus import EventBus
from app.core.events import SLABreachedEvent, TicketCreatedEvent
from app.modules.sla.repository import SLARepository
from app.modules.sla.schemas import SLARead


SLA_HOURS = {"high": 2, "medium": 8, "low": 24}


class SLAService:
    def __init__(
        self,
        session: AsyncSession,
        event_bus: EventBus,
        session_factory: async_sessionmaker[AsyncSession] | None = None,
    ) -> None:
        self.repository = SLARepository(session)
        self.event_bus = event_bus
        self.session_factory = session_factory

    async def handle_ticket_created(self, event: TicketCreatedEvent) -> SLARead:
        existing = await self.repository.get_by_ticket(event.ticket_id)
        if existing:
            return SLARead.model_validate(existing)
        created_at = event.created_at
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        deadline = created_at + timedelta(hours=SLA_HOURS[event.priority])
        record = await self.repository.create(event.ticket_id, deadline)
        return SLARead.model_validate(record)

    async def get_by_ticket(self, ticket_id: UUID) -> SLARead:
        record = await self.repository.get_by_ticket(ticket_id)
        if record is None:
            raise HTTPException(status_code=404, detail="SLA record not found")
        return SLARead.model_validate(record)

    async def check_overdue(
        self, now: datetime | None = None
    ) -> list[SLARead]:
        current_time = now or datetime.now(timezone.utc)
        records = await self.repository.overdue(current_time)
        breached: list[SLARead] = []
        for record in records:
            if self.session_factory is None:
                raise RuntimeError("A session factory is required to resolve ticket owners")
            from app.modules.tickets.service import get_ticket_author_id

            author_id = await get_ticket_author_id(self.session_factory, record.ticket_id)
            if author_id is None:
                continue
            record.is_breached = True
            await self.repository.save(record)
            await self.event_bus.publish(
                SLABreachedEvent(
                    ticket_id=record.ticket_id,
                    author_id=author_id,
                    deadline_at=record.deadline_at,
                )
            )
            breached.append(SLARead.model_validate(record))
        return breached
