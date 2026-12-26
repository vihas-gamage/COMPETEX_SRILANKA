from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ErrorEnvelope(BaseModel):
    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)
    request_id: str


class StatsOut(BaseModel):
    total_published: int
    open_now: int
    closing_soon: int
    verified_organisers: int
    verified_sources: int
    updated_at: datetime


class ProvinceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    code: str
    name_en: str
    name_si: str
    name_ta: str
    open_count: int = 0


class DistrictOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    code: str
    province_code: str
    name_en: str
    name_si: str
    name_ta: str
    open_count: int = 0


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    slug: str
    name: str
    name_si: str | None = None
    name_ta: str | None = None
    description: str | None = None
    icon: str
    color_token: str
    parent_id: str | None = None
    open_count: int = 0
    subcategories: list["CategoryOut"] = Field(default_factory=list)


class OrganisationSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    slug: str
    name: str
    org_type: str
    website_url: str | None = None
    logo_url: str | None = None
    verification_status: str
    province_code: str | None = None
    district_code: str | None = None
    open_competitions_count: int = 0


class OrganisationDetailOut(OrganisationSummaryOut):
    description: str | None = None
    official_email_domain: str | None = None
    verified_at: datetime | None = None
    competitions: list["CompetitionCardOut"] = Field(default_factory=list)


class CompetitionCardOut(BaseModel):
    id: str
    slug: str
    title: str
    short_description: str
    organiser: OrganisationSummaryOut
    category_slug: str
    category_name: str
    category_color: str
    category_icon: str
    subcategory_slug: str | None = None
    subcategory_name: str | None = None
    eligibility_summary: str
    education_levels: list[str]
    al_streams: list[str]
    format: str
    scope: str
    location_text: str | None = None
    province_code: str | None = None
    district_code: str | None = None
    is_free: bool | None = None
    registration_fee: Decimal | None = None
    fee_currency: str = "LKR"
    prize_amount: Decimal | None = None
    prize_currency: str = "LKR"
    prize_summary: str | None = None
    registration_start: datetime | None = None
    registration_deadline: datetime | None = None
    registration_deadline_precision: str
    competition_start: datetime | None = None
    competition_end: datetime | None = None
    computed_status: str
    is_registration_open: bool
    urgency: str
    seconds_remaining: int | None = None
    deadline_display: str
    verification_status: str
    featured: bool
    banner_url: str | None = None
    registration_url: str | None = None
    official_source_url: str
    last_verified_at: datetime | None = None
    created_at: datetime
    is_saved: bool = False
    recommendation_reason: str | None = None


class CompetitionDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    title: str
    document_type: str
    file_url: str
    mime_type: str | None = None
    file_size_bytes: int | None = None


class CompetitionSourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    source_name: str
    source_url: str
    is_primary: bool
    last_checked_at: datetime | None = None


class FieldProvenanceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    field_name: str
    field_value: str
    source_url: str
    evidence_text: str
    confidence: float
    extracted_at: datetime


class CompetitionUpdateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    change_type: str
    field_name: str | None = None
    old_value: str | None = None
    new_value: str | None = None
    summary: str
    source_url: str | None = None
    detected_at: datetime


class CompetitionDetailOut(CompetitionCardOut):
    description: str
    rules_summary: str | None = None
    min_age: int | None = None
    max_age: int | None = None
    participation_type: str
    team_min: int | None = None
    team_max: int | None = None
    institution_restriction: str | None = None
    nationality_restriction: str | None = None
    eligibility_notes: str | None = None
    registration_start_precision: str
    competition_start_precision: str
    competition_end_precision: str
    announcement_published_at: datetime | None = None
    contact_email: str | None = None
    view_count: int
    documents: list[CompetitionDocumentOut] = Field(default_factory=list)
    sources: list[CompetitionSourceOut] = Field(default_factory=list)
    provenance: list[FieldProvenanceOut] = Field(default_factory=list)
    updates: list[CompetitionUpdateOut] = Field(default_factory=list)
    related: list[CompetitionCardOut] = Field(default_factory=list)


class CompetitionSourcesBundleOut(BaseModel):
    competition_id: str
    slug: str
    verification_status: str
    last_verified_at: datetime | None = None
    sources: list[CompetitionSourceOut]
    provenance: list[FieldProvenanceOut]
    updates: list[CompetitionUpdateOut]


class PaginatedCompetitionsOut(BaseModel):
    items: list[CompetitionCardOut]
    next_cursor: str | None = None
    total_count: int
    facets: dict[str, dict[str, int]] = Field(default_factory=dict)


class SearchSuggestionItem(BaseModel):
    kind: str  # competition | organisation | category
    id: str
    slug: str
    title: str
    subtitle: str | None = None


class SearchSuggestOut(BaseModel):
    query: str
    suggestions: list[SearchSuggestionItem]
    total_matches: int


class EligibilityCheckIn(BaseModel):
    competition_slug: str
    education_level: str | None = None
    al_stream: str | None = None
    age: int | None = None
    team_size: int | None = None
    is_sri_lankan_resident: bool = True


class EligibilityCheckOut(BaseModel):
    eligible: bool
    status: str  # eligible | likely_eligible | not_eligible | unknown
    reasons: list[str]
    warnings: list[str] = Field(default_factory=list)


class NewsletterSubscribeIn(BaseModel):
    email: EmailStr
    preferred_categories: list[str] = Field(default_factory=list)
    education_level: str | None = None
