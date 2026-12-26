from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IdMixin, SoftDeleteMixin, TimestampMixin


class Organisation(Base, IdMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "organisations"

    slug: Mapped[str] = mapped_column(String(140), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    org_type: Mapped[str] = mapped_column(String(64), nullable=False, default="institution")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    website_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    official_email_domain: Mapped[str | None] = mapped_column(String(160), nullable=True)
    logo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    country: Mapped[str] = mapped_column(String(8), default="LK", nullable=False)
    province_code: Mapped[str | None] = mapped_column(
        String(16), ForeignKey("provinces.code", ondelete="SET NULL"), nullable=True
    )
    district_code: Mapped[str | None] = mapped_column(
        String(16), ForeignKey("districts.code", ondelete="SET NULL"), nullable=True
    )
    owner_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # unverified | pending | verified | suspended
    verification_status: Mapped[str] = mapped_column(
        String(32), default="unverified", nullable=False, index=True
    )
    is_suspended: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    verifications: Mapped[list["OrganisationVerification"]] = relationship(
        "OrganisationVerification", back_populates="organisation", cascade="all, delete-orphan"
    )


class OrganisationVerification(Base, IdMixin, TimestampMixin):
    __tablename__ = "organisation_verifications"

    organisation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organisations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    requested_by_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    evidence_type: Mapped[str] = mapped_column(String(64), nullable=False)
    evidence_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    evidence_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    # pending | approved | rejected
    decision: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    reviewed_by_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    organisation: Mapped["Organisation"] = relationship("Organisation", back_populates="verifications")
