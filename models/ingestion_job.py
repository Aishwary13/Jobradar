import uuid
from datetime import datetime

from sqlalchemy import (
    String,
    DateTime,
    Integer,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base
from sqlalchemy import ForeignKey


class IngestionJob(Base):
    __tablename__ = "ingestion_jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("accounts.id"),
        nullable=False,
    )

    job_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending",
    )

    start_date: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    end_date: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    total_emails: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    processed_emails: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    failed_emails: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    execution_plan: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    agent_outputs: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )