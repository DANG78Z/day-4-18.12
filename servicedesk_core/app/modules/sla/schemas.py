from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class SLARead(BaseModel):
    id: UUID
    ticket_id: UUID
    deadline_at: datetime
    is_breached: bool

    model_config = ConfigDict(from_attributes=True)
