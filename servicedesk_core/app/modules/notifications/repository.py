from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notifications.models import NotificationLog


class NotificationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, **values: object) -> NotificationLog:
        notification = NotificationLog(**values)
        self.session.add(notification)
        await self.session.commit()
        await self.session.refresh(notification)
        return notification

    async def list_for_recipient(self, recipient_id: UUID) -> list[NotificationLog]:
        result = await self.session.execute(
            select(NotificationLog)
            .where(NotificationLog.recipient_id == recipient_id)
            .order_by(NotificationLog.sent_at.desc())
        )
        return list(result.scalars().all())
