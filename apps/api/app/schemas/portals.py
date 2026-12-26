from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=140)
    role: str = Field(default="user")  # user | organiser


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class PasswordResetRequestIn(BaseModel):
    email: EmailStr


class PasswordResetConfirmIn(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


class UserProfileIn(BaseModel):
    education_level: str | None = None
    al_stream: str | None = None
    institution_name: str | None = None
    interest_category_slugs: list[str] = Field(default_factory=list)
    preferred_formats: list[str] = Field(default_factory=list)
    province_code: str | None = None
    district_code: str | None = None
    age: int | None = Field(default=None, ge=5, le=100)
    onboarding_completed: bool | None = None


class UserProfileOut(UserProfileIn):
    model_config = ConfigDict(from_attributes=True)
    onboarding_completed: bool = False


class NotificationPrefIn(BaseModel):
    email_enabled: bool = True
    in_app_enabled: bool = True
    push_enabled: bool = False
    digest_frequency: str = "weekly"
    remind_7_days: bool = True
    remind_1_day: bool = True
    alert_deadline_extension: bool = True
    alert_new_matches: bool = True
    quiet_hours_start_colombo: int = Field(default=22, ge=0, le=23)
    quiet_hours_end_colombo: int = Field(default=7, ge=0, le=23)


class NotificationPrefOut(NotificationPrefIn):
    model_config = ConfigDict(from_attributes=True)


class UserMeOut(BaseModel):
    id: str
    email: str
    full_name: str
    is_email_verified: bool
    preferred_locale: str
    roles: list[str]
    profile: UserProfileOut | None = None
    notification_preferences: NotificationPrefOut | None = None
    csrf_token: str | None = None


class SaveCompetitionIn(BaseModel):
    competition_id: str
    collection_id: str | None = None
    notes: str | None = None


class CollectionIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None


class CollectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    description: str | None = None
    item_count: int = 0


class TrackingIn(BaseModel):
    status: str = Field(pattern="^(viewed|applied|completed)$")


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    competition_id: str | None = None
    notification_type: str
    title: str
    body: str
    action_url: str | None = None
    channel: str
    is_read: bool
    created_at: datetime


class LinkSubmissionIn(BaseModel):
    source_url: str = Field(min_length=8, max_length=600)
    submitter_name: str | None = None
    submitter_email: EmailStr | None = None
    notes: str | None = None
    announcement_text_hint: str | None = None


class OrganiserCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    org_type: str = Field(default="student_society")
    description: str | None = None
    website_url: str | None = None
    official_email_domain: str | None = None
    province_code: str | None = None
    district_code: str | None = None


class OrganiserVerificationRequestIn(BaseModel):
    organisation_id: str
    evidence_type: str = Field(default="official_domain_email")
    evidence_url: str | None = None
    evidence_notes: str | None = None


class CompetitionWriteIn(BaseModel):
    title: str = Field(min_length=3, max_length=240)
    short_description: str = Field(min_length=10, max_length=400)
    description: str = Field(min_length=15)
    rules_summary: str | None = None
    organiser_id: str
    primary_category_slug: str
    subcategory_slug: str | None = None
    eligibility_summary: str = Field(min_length=3)
    education_levels: list[str] = Field(default_factory=list)
    al_streams: list[str] = Field(default_factory=list)
    min_age: int | None = None
    max_age: int | None = None
    participation_type: str = "both"
    team_min: int | None = None
    team_max: int | None = None
    scope: str = "national"
    location_text: str | None = None
    province_code: str | None = None
    district_code: str | None = None
    format: str = "hybrid"
    is_free: bool | None = None
    registration_fee: Decimal | None = None
    fee_currency: str = "LKR"
    prize_amount: Decimal | None = None
    prize_currency: str = "LKR"
    prize_summary: str | None = None
    registration_start: datetime | None = None
    registration_start_precision: str = "unknown"
    registration_deadline: datetime | None = None
    registration_deadline_precision: str = "unknown"
    competition_start: datetime | None = None
    competition_start_precision: str = "unknown"
    competition_end: datetime | None = None
    competition_end_precision: str = "unknown"
    registration_url: str | None = None
    official_source_url: str
    status_override: str | None = None
    featured: bool = False


class ReviewDecisionIn(BaseModel):
    decision: str = Field(pattern="^(approve|reject|needs_changes)$")
    verification_level: str = Field(default="source_confirmed")
    reviewer_notes: str | None = None
    overrides: dict[str, Any] = Field(default_factory=dict)


class SourceWriteIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    org_type: str = "institution"
    url: str = Field(min_length=8, max_length=600)
    supported_categories: list[str] = Field(default_factory=list)
    discovery_method: str = "html"
    monitoring_frequency_hours: int = Field(default=24, ge=1, le=720)
    is_enabled: bool = True


class DedupeMergeIn(BaseModel):
    primary_competition_id: str
    duplicate_competition_id: str


class DedupeSplitIn(BaseModel):
    decision_id: str
