from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class NotificationRead(BaseModel):
    id: UUID
    recipient_id: UUID
    message: str
    channel: str
    sent_at: datetime

    model_config = ConfigDict(from_attributes=True)
