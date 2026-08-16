import uuid
from datetime import datetime

from sqlalchemy import (
    String,
    Text,
    DateTime,
    Float,
    Integer,
    ForeignKey,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class EmailRecord(Base):
    __tablename__ = "email_records"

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

    application_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("applications.id"),
        nullable=True,
    )

    # ---------------------------------------------------------
    # Raw Gmail data
    # ---------------------------------------------------------

    gmail_message_id: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
    )

    raw_sender: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    raw_subject: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    raw_snippet: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    received_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    # ---------------------------------------------------------
    # Extraction output
    # ---------------------------------------------------------

    extracted_company: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    extracted_role: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    extracted_email_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    extracted_deadline: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    extraction_confidence: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    # ---------------------------------------------------------
    # Pipeline stage status
    # ---------------------------------------------------------

    extraction_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending",
    )

    mapping_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending",
    )

    mapping_reasoning: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    action_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending",
    )

    action_taken: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    # ---------------------------------------------------------
    # Retry / failure tracking
    # ---------------------------------------------------------

    retry_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    retry_claimed_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    last_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    error_log: Mapped[list] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )

    last_attempted_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
    )