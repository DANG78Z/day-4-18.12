from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.modules.notifications.schemas import NotificationRead
from app.modules.notifications.service import NotificationService
from app.modules.users.router import get_current_user
from app.modules.users.schemas import UserRead

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationRead])
async def list_notifications(
    user: Annotated[UserRead, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[NotificationRead]:
    return await NotificationService(session).list_for_recipient(user.id)
