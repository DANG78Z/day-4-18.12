from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.models import Base


class SLARecord(Base):
    __tablename__ = "sla_records"
    __table_args__ = (UniqueConstraint("ticket_id"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    ticket_id: Mapped[UUID] = mapped_column(index=True)
    deadline_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    is_breached: Mapped[bool] = mapped_column(Boolean, default=False)
