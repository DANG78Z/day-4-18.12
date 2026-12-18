from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.sla.models import SLARecord


class SLARepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_ticket(self, ticket_id: UUID) -> SLARecord | None:
        result = await self.session.execute(
            select(SLARecord).where(SLARecord.ticket_id == ticket_id)
        )
        return result.scalar_one_or_none()

    async def create(self, ticket_id: UUID, deadline_at: datetime) -> SLARecord:
        record = SLARecord(ticket_id=ticket_id, deadline_at=deadline_at, is_breached=False)
        self.session.add(record)
        await self.session.commit()
        await self.session.refresh(record)
        return record

    async def overdue(self, now: datetime) -> list[SLARecord]:
        result = await self.session.execute(
            select(SLARecord).where(
                SLARecord.deadline_at <= now, SLARecord.is_breached.is_(False)
            )
        )
        return list(result.scalars().all())

    async def save(self, record: SLARecord) -> SLARecord:
        await self.session.commit()
        await self.session.refresh(record)
        return record
