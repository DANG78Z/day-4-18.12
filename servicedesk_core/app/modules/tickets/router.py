from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.event_bus import EventBus
from app.modules.tickets.schemas import (
    CommentCreate,
    CommentRead,
    TicketAssignment,
    TicketCreate,
    TicketPriority,
    TicketRead,
    TicketStatus,
    TicketStatusUpdate,
)
from app.modules.tickets.service import TicketService
from app.modules.users.router import get_current_user, require_role
from app.modules.users.schemas import UserRead
from app.modules.users.service import UserService

router = APIRouter(prefix="/tickets", tags=["tickets"])


def get_ticket_service(
    request: Request, session: Annotated[AsyncSession, Depends(get_session)]
) -> TicketService:
    return TicketService(session, request.app.state.event_bus, UserService(session))


@router.post(
    "",
    response_model=TicketRead,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"description": "Authentication required"}},
)
async def create_ticket(
    data: TicketCreate,
    user: Annotated[UserRead, Depends(require_role("client"))],
    service: Annotated[TicketService, Depends(get_ticket_service)],
) -> TicketRead:
    return await service.create_ticket(data, user)


@router.get("", response_model=list[TicketRead])
async def list_tickets(
    user: Annotated[UserRead, Depends(get_current_user)],
    service: Annotated[TicketService, Depends(get_ticket_service)],
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    ticket_status: Annotated[TicketStatus | None, Query(alias="status")] = None,
    priority: TicketPriority | None = None,
) -> list[TicketRead]:
    return await service.list_tickets(
        user,
        offset=offset,
        limit=limit,
        status_filter=ticket_status.value if ticket_status else None,
        priority_filter=priority.value if priority else None,
    )


@router.get("/{ticket_id}", response_model=TicketRead, responses={404: {"description": "Not found"}})
async def get_ticket(
    ticket_id: UUID,
    user: Annotated[UserRead, Depends(get_current_user)],
    service: Annotated[TicketService, Depends(get_ticket_service)],
) -> TicketRead:
    ticket = await service.get_ticket(ticket_id)
    if user.role == "client" and ticket.author_id != user.id:
        raise HTTPException(status_code=403, detail="Cannot view this ticket")
    return ticket


@router.patch("/{ticket_id}/assignee", response_model=TicketRead)
async def assign_ticket(
    ticket_id: UUID,
    data: TicketAssignment,
    _: Annotated[UserRead, Depends(require_role("agent", "admin"))],
    service: Annotated[TicketService, Depends(get_ticket_service)],
) -> TicketRead:
    return await service.assign_ticket(ticket_id, data)


@router.patch("/{ticket_id}/status", response_model=TicketRead)
async def change_status(
    ticket_id: UUID,
    data: TicketStatusUpdate,
    _: Annotated[UserRead, Depends(require_role("agent", "admin"))],
    service: Annotated[TicketService, Depends(get_ticket_service)],
) -> TicketRead:
    return await service.change_status(ticket_id, data)


@router.post("/{ticket_id}/comments", response_model=CommentRead, status_code=201)
async def add_comment(
    ticket_id: UUID,
    data: CommentCreate,
    user: Annotated[UserRead, Depends(get_current_user)],
    service: Annotated[TicketService, Depends(get_ticket_service)],
) -> CommentRead:
    return await service.add_comment(ticket_id, user, data)


@router.get("/{ticket_id}/comments", response_model=list[CommentRead])
async def list_comments(
    ticket_id: UUID,
    user: Annotated[UserRead, Depends(get_current_user)],
    service: Annotated[TicketService, Depends(get_ticket_service)],
) -> list[CommentRead]:
    return await service.list_comments(ticket_id, user)
