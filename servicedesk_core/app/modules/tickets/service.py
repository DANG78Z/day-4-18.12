from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.event_bus import EventBus
from app.core.events import TicketCreatedEvent, TicketStatusChangedEvent
from app.modules.tickets.models import Ticket
from app.modules.tickets.repository import TicketRepository
from app.modules.tickets.schemas import (
    CommentCreate,
    CommentRead,
    TicketAssignment,
    TicketCreate,
    TicketRead,
    TicketStatus,
    TicketStatusUpdate,
)
from app.modules.users.schemas import UserRead
from app.modules.users.service import UserService


TRANSITIONS = {
    TicketStatus.NEW: {TicketStatus.IN_PROGRESS},
    TicketStatus.IN_PROGRESS: {TicketStatus.RESOLVED},
    TicketStatus.RESOLVED: {TicketStatus.CLOSED, TicketStatus.IN_PROGRESS},
    TicketStatus.CLOSED: set(),
}


class TicketService:
    def __init__(
        self,
        session: AsyncSession,
        event_bus: EventBus,
        users: UserService,
    ) -> None:
        self.repository = TicketRepository(session)
        self.event_bus = event_bus
        self.users = users

    async def create_ticket(self, data: TicketCreate, author: UserRead) -> TicketRead:
        ticket = await self.repository.create(
            title=data.title,
            description=data.description,
            priority=data.priority.value,
            status=TicketStatus.NEW.value,
            author_id=author.id,
            assignee_id=None,
        )
        await self.event_bus.publish(
            TicketCreatedEvent(
                ticket_id=ticket.id,
                title=ticket.title,
                priority=ticket.priority,
                author_id=ticket.author_id,
                created_at=ticket.created_at,
            )
        )
        return TicketRead.model_validate(ticket)

    async def get_ticket(self, ticket_id: UUID) -> TicketRead:
        ticket = await self.repository.get(ticket_id)
        if ticket is None:
            raise HTTPException(status_code=404, detail="Ticket not found")
        return TicketRead.model_validate(ticket)

    async def list_tickets(
        self,
        user: UserRead,
        *,
        offset: int,
        limit: int,
        status_filter: str | None,
        priority_filter: str | None,
    ) -> list[TicketRead]:
        author_id = user.id if user.role == "client" else None
        tickets = await self.repository.list(
            offset=offset,
            limit=limit,
            status_filter=status_filter,
            priority_filter=priority_filter,
            author_id=author_id,
        )
        return [TicketRead.model_validate(ticket) for ticket in tickets]

    async def assign_ticket(
        self, ticket_id: UUID, data: TicketAssignment
    ) -> TicketRead:
        ticket = await self._get_model(ticket_id)
        assignee = await self.users.get_user_by_id(data.assignee_id)
        if assignee is None or assignee.role not in {"agent", "admin"}:
            raise HTTPException(status_code=400, detail="Assignee must be an agent")
        ticket.assignee_id = assignee.id
        return TicketRead.model_validate(await self.repository.save(ticket))

    async def change_status(
        self, ticket_id: UUID, data: TicketStatusUpdate
    ) -> TicketRead:
        ticket = await self._get_model(ticket_id)
        old_status = TicketStatus(ticket.status)
        if data.status not in TRANSITIONS[old_status]:
            raise HTTPException(
                status_code=400,
                detail=f"Transition from {old_status.value} to {data.status.value} is not allowed",
            )
        ticket.status = data.status.value
        await self.repository.save(ticket)
        await self.event_bus.publish(
            TicketStatusChangedEvent(
                ticket_id=ticket.id,
                title=ticket.title,
                old_status=old_status.value,
                new_status=ticket.status,
                author_id=ticket.author_id,
            )
        )
        return TicketRead.model_validate(ticket)

    async def add_comment(
        self, ticket_id: UUID, author: UserRead, data: CommentCreate
    ) -> CommentRead:
        ticket = await self._get_model(ticket_id)
        if author.role == "client" and ticket.author_id != author.id:
            raise HTTPException(status_code=403, detail="Cannot comment on this ticket")
        comment = await self.repository.create_comment(
            ticket_id=ticket_id, author_id=author.id, text=data.text
        )
        return CommentRead.model_validate(comment)

    async def list_comments(
        self, ticket_id: UUID, user: UserRead
    ) -> list[CommentRead]:
        ticket = await self._get_model(ticket_id)
        if user.role == "client" and ticket.author_id != user.id:
            raise HTTPException(status_code=403, detail="Cannot view this ticket")
        comments = await self.repository.list_comments(ticket_id)
        return [CommentRead.model_validate(comment) for comment in comments]

    async def _get_model(self, ticket_id: UUID) -> Ticket:
        ticket = await self.repository.get(ticket_id)
        if ticket is None:
            raise HTTPException(status_code=404, detail="Ticket not found")
        return ticket


async def get_ticket_author_id(
    session_factory: async_sessionmaker[AsyncSession], ticket_id: UUID
) -> UUID | None:
    async with session_factory() as session:
        ticket = await TicketRepository(session).get(ticket_id)
        return ticket.author_id if ticket else None
