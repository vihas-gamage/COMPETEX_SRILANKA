from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import IdMixin, TimestampMixin


class UserCollection(Base, IdMixin, TimestampMixin):
    __tablename__ = "user_collections"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_user_collection_name"),)

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(300), nullable=True)


class SavedCompetition(Base, IdMixin, TimestampMixin):
    __tablename__ = "saved_competitions"
    __table_args__ = (
        UniqueConstraint("user_id", "competition_id", name="uq_user_saved_comp"),
    )

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    competition_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("competitions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    collection_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("user_collections.id", ondelete="SET NULL"), nullable=True
    )
    notes: Mapped[str | None] = mapped_column(String(300), nullable=True)


class UserCompetitionTracking(Base, IdMixin, TimestampMixin):
    __tablename__ = "user_competition_tracking"
    __table_args__ = (
        UniqueConstraint("user_id", "competition_id", name="uq_user_track_comp"),
    )

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    competition_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("competitions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # viewed | applied | completed
    status: Mapped[str] = mapped_column(String(24), default="viewed", nullable=False, index=True)
    last_viewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    applied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Notification(Base, IdMixin, TimestampMixin):
    __tablename__ = "notifications"
    __table_args__ = (
        UniqueConstraint("user_id", "dedupe_key", name="uq_notification_user_dedupe"),
    )

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    competition_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("competitions.id", ondelete="SET NULL"), nullable=True
    )
    # deadline_7d | deadline_1d | deadline_extended | registration_opened | new_match | submission_status
    notification_type: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    dedupe_key: Mapped[str] = mapped_column(String(180), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    action_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    channel: Mapped[str] = mapped_column(String(24), default="in_app", nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class NewsletterSubscription(Base, IdMixin, TimestampMixin):
    __tablename__ = "newsletter_subscriptions"

    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    preferred_categories: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    education_level: Mapped[str | None] = mapped_column(String(48), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    unsubscribe_token: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)


class CommunitySubmission(Base, IdMixin, TimestampMixin):
    __tablename__ = "community_submissions"

    # link | poster
    submission_type: Mapped[str] = mapped_column(String(24), nullable=False)
    submitted_by_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    submitter_name: Mapped[str | None] = mapped_column(String(140), nullable=True)
    submitter_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(600), nullable=True)
    poster_file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    # pending_review | approved | rejected
    status: Mapped[str] = mapped_column(String(32), default="pending_review", nullable=False, index=True)
    review_task_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    published_competition_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("competitions.id", ondelete="SET NULL"), nullable=True
    )


class AuditLog(Base, IdMixin, TimestampMixin):
    __tablename__ = "audit_logs"

    actor_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(String(96), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    entity_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    before_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    after_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
