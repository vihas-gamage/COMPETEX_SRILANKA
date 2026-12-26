from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import IdMixin, SoftDeleteMixin, TimestampMixin


class User(Base, IdMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(140), nullable=False)
    is_email_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    preferred_locale: Mapped[str] = mapped_column(String(8), default="en", nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    roles: Mapped[list["UserRole"]] = relationship(
        "UserRole", back_populates="user", cascade="all, delete-orphan", lazy="selectin"
    )
    profile: Mapped["UserProfile | None"] = relationship(
        "UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan", lazy="selectin"
    )
    notification_preferences: Mapped["UserNotificationPreference | None"] = relationship(
        "UserNotificationPreference",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    @property
    def role_names(self) -> list[str]:
        return [r.role for r in self.roles]


class UserRole(Base, IdMixin, TimestampMixin):
    __tablename__ = "user_roles"
    __table_args__ = (UniqueConstraint("user_id", "role", name="uq_user_roles_user_role"),)

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Allowed values: user, organiser, reviewer, admin
    role: Mapped[str] = mapped_column(String(32), nullable=False, index=True)

    user: Mapped["User"] = relationship("User", back_populates="roles")


class UserProfile(Base, IdMixin, TimestampMixin):
    __tablename__ = "user_profiles"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    education_level: Mapped[str | None] = mapped_column(String(48), nullable=True)
    al_stream: Mapped[str | None] = mapped_column(String(32), nullable=True)
    institution_name: Mapped[str | None] = mapped_column(String(180), nullable=True)
    interest_category_slugs: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    preferred_formats: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    province_code: Mapped[str | None] = mapped_column(
        String(16), ForeignKey("provinces.code", ondelete="SET NULL"), nullable=True
    )
    district_code: Mapped[str | None] = mapped_column(
        String(16), ForeignKey("districts.code", ondelete="SET NULL"), nullable=True
    )
    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="profile")


class UserNotificationPreference(Base, IdMixin, TimestampMixin):
    __tablename__ = "user_notification_preferences"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    email_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    in_app_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    push_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    digest_frequency: Mapped[str] = mapped_column(String(16), default="weekly", nullable=False)
    remind_7_days: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    remind_1_day: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    alert_deadline_extension: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    alert_new_matches: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    quiet_hours_start_colombo: Mapped[int] = mapped_column(Integer, default=22, nullable=False)
    quiet_hours_end_colombo: Mapped[int] = mapped_column(Integer, default=7, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="notification_preferences")
