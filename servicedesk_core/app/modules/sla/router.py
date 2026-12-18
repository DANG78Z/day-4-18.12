from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.event_bus import EventBus
from app.modules.sla.schemas import SLARead
from app.modules.sla.service import SLAService
from app.modules.users.router import require_role
from app.modules.users.schemas import UserRead

router = APIRouter(prefix="/sla", tags=["sla"])


def get_sla_service(
    request: Request, session: Annotated[AsyncSession, Depends(get_session)]
) -> SLAService:
    return SLAService(
        session, request.app.state.event_bus, request.app.state.session_factory
    )


@router.get("/tickets/{ticket_id}", response_model=SLARead)
async def get_ticket_sla(
    ticket_id: UUID,
    _: Annotated[UserRead, Depends(require_role("agent", "admin"))],
    service: Annotated[SLAService, Depends(get_sla_service)],
) -> SLARead:
    return await service.get_by_ticket(ticket_id)


@router.post("/check-overdue", response_model=list[SLARead])
async def check_overdue(
    _: Annotated[UserRead, Depends(require_role("admin"))],
    service: Annotated[SLAService, Depends(get_sla_service)],
) -> list[SLARead]:
    return await service.check_overdue(datetime.now(timezone.utc))
