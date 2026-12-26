from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import IdMixin, SoftDeleteMixin, TimestampMixin


class Source(Base, IdMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "sources"

    external_id: Mapped[str | None] = mapped_column(String(32), unique=True, nullable=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    org_type: Mapped[str] = mapped_column(String(64), nullable=False)
    organisation_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("organisations.id", ondelete="SET NULL"), nullable=True
    )
    url: Mapped[str] = mapped_column(String(600), unique=True, nullable=False)
    country: Mapped[str] = mapped_column(String(8), default="LK", nullable=False)
    supported_categories: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    # rss | sitemap | html | api | submission | social_manual
    discovery_method: Mapped[str] = mapped_column(String(32), default="html", nullable=False)
    robots_allows: Mapped[str] = mapped_column(String(16), default="unknown", nullable=False)
    tos_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    monitoring_frequency_hours: Mapped[int] = mapped_column(Integer, default=24, nullable=False)
    # verified | inaccessible | unverified | disabled
    status: Mapped[str] = mapped_column(String(32), default="unverified", nullable=False, index=True)
    reliability_rating: Mapped[float] = mapped_column(Float, default=0.75, nullable=False)
    health_score: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    consecutive_failures: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    etag: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_modified_header: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_successful_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class SourceSnapshot(Base, IdMixin, TimestampMixin):
    __tablename__ = "source_snapshots"

    source_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("sources.id", ondelete="SET NULL"), nullable=True, index=True
    )
    fetched_url: Mapped[str] = mapped_column(String(600), nullable=False, index=True)
    http_status: Mapped[int] = mapped_column(Integer, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    normalized_text: Mapped[str] = mapped_column(Text, nullable=False)
    title_hint: Mapped[str | None] = mapped_column(String(300), nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SourceMonitoringLog(Base, IdMixin, TimestampMixin):
    __tablename__ = "source_monitoring_logs"

    source_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    http_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    items_found: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    items_changed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)


class DiscoveryJob(Base, IdMixin, TimestampMixin):
    __tablename__ = "discovery_jobs"

    source_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("sources.id", ondelete="SET NULL"), nullable=True, index=True
    )
    job_type: Mapped[str] = mapped_column(String(48), nullable=False)
    # queued | running | succeeded | failed
    status: Mapped[str] = mapped_column(String(24), default="queued", nullable=False, index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    stats_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)


class ExtractionRun(Base, IdMixin, TimestampMixin):
    __tablename__ = "extraction_runs"

    snapshot_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("source_snapshots.id", ondelete="SET NULL"), nullable=True, index=True
    )
    provider: Mapped[str] = mapped_column(String(48), nullable=False)
    model_name: Mapped[str] = mapped_column(String(96), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    is_competition: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_sri_lanka_relevant: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    overall_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    extracted_payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    dropped_fields: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_cost_usd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)


class DedupeDecision(Base, IdMixin, TimestampMixin):
    __tablename__ = "dedupe_decisions"

    primary_competition_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("competitions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    duplicate_competition_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("competitions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    candidate_title: Mapped[str] = mapped_column(String(240), nullable=False)
    candidate_source_url: Mapped[str] = mapped_column(String(600), nullable=False)
    similarity_score: Mapped[float] = mapped_column(Float, nullable=False)
    signals_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    # candidate | merged | rejected | split
    decision: Mapped[str] = mapped_column(String(24), default="candidate", nullable=False, index=True)
    decided_by_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reversible_snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class ReviewTask(Base, IdMixin, TimestampMixin):
    __tablename__ = "review_tasks"

    # extraction | community_submission | conflict | organiser_submission
    task_type: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    # pending | approved | rejected | needs_changes
    status: Mapped[str] = mapped_column(String(24), default="pending", nullable=False, index=True)
    competition_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("competitions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    extraction_run_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("extraction_runs.id", ondelete="SET NULL"), nullable=True
    )
    submission_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(600), nullable=True)
    raw_source_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    proposed_payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    evidence_map: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    reason: Mapped[str] = mapped_column(String(300), nullable=False)
    reviewed_by_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
