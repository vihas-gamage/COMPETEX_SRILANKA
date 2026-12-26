from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IdMixin, SoftDeleteMixin, TimestampMixin


class Competition(Base, IdMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "competitions"
    __table_args__ = (
        Index("ix_comp_verif_deadline", "verification_status", "registration_deadline"),
        Index("ix_comp_fixture_del_deadline", "is_fixture", "deleted_at", "registration_deadline"),
        Index("ix_comp_cat_deadline", "primary_category_id", "registration_deadline"),
    )

    slug: Mapped[str] = mapped_column(String(180), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(240), nullable=False, index=True)
    normalized_title: Mapped[str] = mapped_column(String(240), nullable=False, index=True)
    short_description: Mapped[str] = mapped_column(String(400), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    rules_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    organiser_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organisations.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    primary_category_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    subcategory_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Structured eligibility (Sri Lanka context)
    eligibility_summary: Mapped[str] = mapped_column(Text, nullable=False)
    education_levels: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    al_streams: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    min_age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    participation_type: Mapped[str] = mapped_column(String(32), default="both", nullable=False)
    team_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    team_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    institution_restriction: Mapped[str | None] = mapped_column(String(200), nullable=True)
    nationality_restriction: Mapped[str | None] = mapped_column(String(120), nullable=True)
    eligibility_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Geography & format
    country: Mapped[str] = mapped_column(String(8), default="LK", nullable=False)
    scope: Mapped[str] = mapped_column(String(32), default="national", nullable=False)
    location_text: Mapped[str | None] = mapped_column(String(200), nullable=True)
    province_code: Mapped[str | None] = mapped_column(
        String(16), ForeignKey("provinces.code", ondelete="SET NULL"), nullable=True, index=True
    )
    district_code: Mapped[str | None] = mapped_column(
        String(16), ForeignKey("districts.code", ondelete="SET NULL"), nullable=True, index=True
    )
    # online | physical | hybrid
    format: Mapped[str] = mapped_column(String(24), default="hybrid", nullable=False, index=True)

    # Fees & prizes (null = unknown / TBA, never fabricated)
    is_free: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    registration_fee: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    fee_currency: Mapped[str] = mapped_column(String(8), default="LKR", nullable=False)
    prize_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    prize_currency: Mapped[str] = mapped_column(String(8), default="LKR", nullable=False)
    prize_summary: Mapped[str | None] = mapped_column(String(300), nullable=True)

    # Dates & precision columns (stored UTC; rendered Asia/Colombo)
    # precision: exact | day | month | unknown
    registration_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    registration_start_precision: Mapped[str] = mapped_column(String(16), default="unknown", nullable=False)

    registration_deadline: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    registration_deadline_precision: Mapped[str] = mapped_column(String(16), default="unknown", nullable=False)

    competition_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    competition_start_precision: Mapped[str] = mapped_column(String(16), default="unknown", nullable=False)

    competition_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    competition_end_precision: Mapped[str] = mapped_column(String(16), default="unknown", nullable=False)

    announcement_published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Official links & media
    registration_url: Mapped[str | None] = mapped_column(String(600), nullable=True)
    canonical_registration_url: Mapped[str | None] = mapped_column(String(600), nullable=True, index=True)
    official_source_url: Mapped[str] = mapped_column(String(600), nullable=False)
    banner_url: Mapped[str | None] = mapped_column(String(600), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(200), nullable=True)

    # Status override (only postponed | cancelled may be set manually; normal status is computed)
    status_override: Mapped[str | None] = mapped_column(String(24), nullable=True)
    # officially_verified | source_confirmed | community_submitted | needs_review | archived
    verification_status: Mapped[str] = mapped_column(
        String(32), default="needs_review", nullable=False, index=True
    )
    featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    is_fixture: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    view_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    embedding_json: Mapped[list[float] | None] = mapped_column(JSON, nullable=True)
    search_keywords: Mapped[str | None] = mapped_column(Text, nullable=True)
    merged_into_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("competitions.id", ondelete="SET NULL"), nullable=True
    )

    organiser = relationship("Organisation", lazy="selectin")
    primary_category = relationship("Category", foreign_keys=[primary_category_id], lazy="selectin")
    subcategory = relationship("Category", foreign_keys=[subcategory_id], lazy="selectin")
    sources: Mapped[list["CompetitionSource"]] = relationship(
        "CompetitionSource", back_populates="competition", cascade="all, delete-orphan", lazy="selectin"
    )
    provenance: Mapped[list["FieldProvenance"]] = relationship(
        "FieldProvenance", back_populates="competition", cascade="all, delete-orphan"
    )
    updates: Mapped[list["CompetitionUpdate"]] = relationship(
        "CompetitionUpdate", back_populates="competition", cascade="all, delete-orphan"
    )
    documents: Mapped[list["CompetitionDocument"]] = relationship(
        "CompetitionDocument", back_populates="competition", cascade="all, delete-orphan", lazy="selectin"
    )


class CompetitionSource(Base, IdMixin, TimestampMixin):
    __tablename__ = "competition_sources"
    __table_args__ = (
        UniqueConstraint("competition_id", "source_url", name="uq_comp_source_url"),
    )

    competition_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("competitions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("sources.id", ondelete="SET NULL"), nullable=True, index=True
    )
    source_name: Mapped[str] = mapped_column(String(200), nullable=False)
    source_url: Mapped[str] = mapped_column(String(600), nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    competition: Mapped["Competition"] = relationship("Competition", back_populates="sources")


class FieldProvenance(Base, IdMixin):
    __tablename__ = "field_provenance"

    competition_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("competitions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    field_name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    field_value: Mapped[str] = mapped_column(Text, nullable=False)
    source_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("sources.id", ondelete="SET NULL"), nullable=True
    )
    source_url: Mapped[str] = mapped_column(String(600), nullable=False)
    evidence_text: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    extracted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    competition: Mapped["Competition"] = relationship("Competition", back_populates="provenance")


class CompetitionUpdate(Base, IdMixin, TimestampMixin):
    __tablename__ = "competition_updates"

    competition_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("competitions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # deadline_extended | deadline_changed | status_changed | details_updated | source_merged | verified
    change_type: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    field_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    old_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    new_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary: Mapped[str] = mapped_column(String(400), nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(600), nullable=True)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    competition: Mapped["Competition"] = relationship("Competition", back_populates="updates")


class CompetitionDocument(Base, IdMixin, TimestampMixin):
    __tablename__ = "competition_documents"

    competition_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("competitions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    document_type: Mapped[str] = mapped_column(String(48), default="guidelines", nullable=False)
    file_url: Mapped[str] = mapped_column(String(600), nullable=False)
    mime_type: Mapped[str | None] = mapped_column(String(120), nullable=True)
    file_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)

    competition: Mapped["Competition"] = relationship("Competition", back_populates="documents")
