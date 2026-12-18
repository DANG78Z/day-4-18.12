from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tickets.models import Ticket, TicketComment


class TicketRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, ticket_id: UUID) -> Ticket | None:
        return await self.session.get(Ticket, ticket_id)

    async def list(
        self,
        *,
        offset: int,
        limit: int,
        status_filter: str | None,
        priority_filter: str | None,
        author_id: UUID | None = None,
    ) -> list[Ticket]:
        statement = select(Ticket)
        if status_filter:
            statement = statement.where(Ticket.status == status_filter)
        if priority_filter:
            statement = statement.where(Ticket.priority == priority_filter)
        if author_id:
            statement = statement.where(Ticket.author_id == author_id)
        result = await self.session.execute(
            statement.order_by(Ticket.created_at.desc()).offset(offset).limit(limit)
        )
        return list(result.scalars().all())

    async def create(self, **values: object) -> Ticket:
        ticket = Ticket(**values)
        self.session.add(ticket)
        await self.session.commit()
        await self.session.refresh(ticket)
        return ticket

    async def save(self, ticket: Ticket) -> Ticket:
        await self.session.commit()
        await self.session.refresh(ticket)
        return ticket

    async def create_comment(self, **values: object) -> TicketComment:
        comment = TicketComment(**values)
        self.session.add(comment)
        await self.session.commit()
        await self.session.refresh(comment)
        return comment

    async def list_comments(self, ticket_id: UUID) -> list[TicketComment]:
        result = await self.session.execute(
            select(TicketComment)
            .where(TicketComment.ticket_id == ticket_id)
            .order_by(TicketComment.created_at.asc())
        )
        return list(result.scalars().all())
