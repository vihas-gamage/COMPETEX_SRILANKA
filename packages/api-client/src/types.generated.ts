npm/* eslint-disable */
// AUTO-GENERATED FROM packages/api-client/openapi.json — DO NOT EDIT BY HAND.
// OpenAPI title: COMPETEX Sri Lanka API v1.0.0

export interface Body_submit_competition_poster_api_v1_submissions_poster_post {
  poster: string;
  poster_text?: string;
  source_url?: string;
  submitter_name?: string;
  notes?: string;
}

export interface Body_upload_competition_banner_api_v1_organiser_competitions__competition_id__banner_post {
  banner: string;
}

export interface Body_upload_competition_document_api_v1_organiser_competitions__competition_id__documents_post {
  title: string;
  document: string;
}

export interface CategoryOut {
  id: string;
  slug: string;
  name: string;
  name_si?: string | null;
  name_ta?: string | null;
  description?: string | null;
  icon: string;
  color_token: string;
  parent_id?: string | null;
  open_count?: number;
  subcategories?: Array<CategoryOut>;
}

export interface CollectionIn {
  name: string;
  description?: string | null;
}

export interface CollectionOut {
  id: string;
  name: string;
  description?: string | null;
  item_count?: number;
}

export interface CompetitionCardOut {
  id: string;
  slug: string;
  title: string;
  short_description: string;
  organiser: OrganisationSummaryOut;
  category_slug: string;
  category_name: string;
  category_color: string;
  category_icon: string;
  subcategory_slug?: string | null;
  subcategory_name?: string | null;
  eligibility_summary: string;
  education_levels: Array<string>;
  al_streams: Array<string>;
  format: string;
  scope: string;
  location_text?: string | null;
  province_code?: string | null;
  district_code?: string | null;
  is_free?: boolean | null;
  registration_fee?: string | null;
  fee_currency?: string;
  prize_amount?: string | null;
  prize_currency?: string;
  prize_summary?: string | null;
  registration_start?: string | null;
  registration_deadline?: string | null;
  registration_deadline_precision: string;
  competition_start?: string | null;
  competition_end?: string | null;
  computed_status: string;
  is_registration_open: boolean;
  urgency: string;
  seconds_remaining?: number | null;
  deadline_display: string;
  verification_status: string;
  featured: boolean;
  banner_url?: string | null;
  registration_url?: string | null;
  official_source_url: string;
  last_verified_at?: string | null;
  created_at: string;
  is_saved?: boolean;
  recommendation_reason?: string | null;
}

export interface CompetitionDetailOut {
  id: string;
  slug: string;
  title: string;
  short_description: string;
  organiser: OrganisationSummaryOut;
  category_slug: string;
  category_name: string;
  category_color: string;
  category_icon: string;
  subcategory_slug?: string | null;
  subcategory_name?: string | null;
  eligibility_summary: string;
  education_levels: Array<string>;
  al_streams: Array<string>;
  format: string;
  scope: string;
  location_text?: string | null;
  province_code?: string | null;
  district_code?: string | null;
  is_free?: boolean | null;
  registration_fee?: string | null;
  fee_currency?: string;
  prize_amount?: string | null;
  prize_currency?: string;
  prize_summary?: string | null;
  registration_start?: string | null;
  registration_deadline?: string | null;
  registration_deadline_precision: string;
  competition_start?: string | null;
  competition_end?: string | null;
  computed_status: string;
  is_registration_open: boolean;
  urgency: string;
  seconds_remaining?: number | null;
  deadline_display: string;
  verification_status: string;
  featured: boolean;
  banner_url?: string | null;
  registration_url?: string | null;
  official_source_url: string;
  last_verified_at?: string | null;
  created_at: string;
  is_saved?: boolean;
  recommendation_reason?: string | null;
  description: string;
  rules_summary?: string | null;
  min_age?: number | null;
  max_age?: number | null;
  participation_type: string;
  team_min?: number | null;
  team_max?: number | null;
  institution_restriction?: string | null;
  nationality_restriction?: string | null;
  eligibility_notes?: string | null;
  registration_start_precision: string;
  competition_start_precision: string;
  competition_end_precision: string;
  announcement_published_at?: string | null;
  contact_email?: string | null;
  view_count: number;
  documents?: Array<CompetitionDocumentOut>;
  sources?: Array<CompetitionSourceOut>;
  provenance?: Array<FieldProvenanceOut>;
  updates?: Array<CompetitionUpdateOut>;
  related?: Array<CompetitionCardOut>;
}

export interface CompetitionDocumentOut {
  id: string;
  title: string;
  document_type: string;
  file_url: string;
  mime_type?: string | null;
  file_size_bytes?: number | null;
}

export interface CompetitionSourceOut {
  id: string;
  source_name: string;
  source_url: string;
  is_primary: boolean;
  last_checked_at?: string | null;
}

export interface CompetitionSourcesBundleOut {
  competition_id: string;
  slug: string;
  verification_status: string;
  last_verified_at?: string | null;
  sources: Array<CompetitionSourceOut>;
  provenance: Array<FieldProvenanceOut>;
  updates: Array<CompetitionUpdateOut>;
}

export interface CompetitionUpdateOut {
  id: string;
  change_type: string;
  field_name?: string | null;
  old_value?: string | null;
  new_value?: string | null;
  summary: string;
  source_url?: string | null;
  detected_at: string;
}

export interface CompetitionWriteIn {
  title: string;
  short_description: string;
  description: string;
  rules_summary?: string | null;
  organiser_id: string;
  primary_category_slug: string;
  subcategory_slug?: string | null;
  eligibility_summary: string;
  education_levels?: Array<string>;
  al_streams?: Array<string>;
  min_age?: number | null;
  max_age?: number | null;
  participation_type?: string;
  team_min?: number | null;
  team_max?: number | null;
  scope?: string;
  location_text?: string | null;
  province_code?: string | null;
  district_code?: string | null;
  format?: string;
  is_free?: boolean | null;
  registration_fee?: number | string | null;
  fee_currency?: string;
  prize_amount?: number | string | null;
  prize_currency?: string;
  prize_summary?: string | null;
  registration_start?: string | null;
  registration_start_precision?: string;
  registration_deadline?: string | null;
  registration_deadline_precision?: string;
  competition_start?: string | null;
  competition_start_precision?: string;
  competition_end?: string | null;
  competition_end_precision?: string;
  registration_url?: string | null;
  official_source_url: string;
  status_override?: string | null;
  featured?: boolean;
}

export interface DedupeMergeIn {
  primary_competition_id: string;
  duplicate_competition_id: string;
}

export interface DedupeSplitIn {
  decision_id: string;
}

export interface DistrictOut {
  code: string;
  province_code: string;
  name_en: string;
  name_si: string;
  name_ta: string;
  open_count?: number;
}

export interface EligibilityCheckIn {
  competition_slug: string;
  education_level?: string | null;
  al_stream?: string | null;
  age?: number | null;
  team_size?: number | null;
  is_sri_lankan_resident?: boolean;
}

export interface EligibilityCheckOut {
  eligible: boolean;
  status: string;
  reasons: Array<string>;
  warnings?: Array<string>;
}

export interface FieldProvenanceOut {
  id: string;
  field_name: string;
  field_value: string;
  source_url: string;
  evidence_text: string;
  confidence: number;
  extracted_at: string;
}

export interface HTTPValidationError {
  detail?: Array<ValidationError>;
}

export interface LinkSubmissionIn {
  source_url: string;
  submitter_name?: string | null;
  submitter_email?: string | null;
  notes?: string | null;
  announcement_text_hint?: string | null;
}

export interface LoginIn {
  email: string;
  password: string;
}

export interface NewsletterSubscribeIn {
  email: string;
  preferred_categories?: Array<string>;
  education_level?: string | null;
}

export interface NotificationOut {
  id: string;
  competition_id?: string | null;
  notification_type: string;
  title: string;
  body: string;
  action_url?: string | null;
  channel: string;
  is_read: boolean;
  created_at: string;
}

export interface NotificationPrefIn {
  email_enabled?: boolean;
  in_app_enabled?: boolean;
  push_enabled?: boolean;
  digest_frequency?: string;
  remind_7_days?: boolean;
  remind_1_day?: boolean;
  alert_deadline_extension?: boolean;
  alert_new_matches?: boolean;
  quiet_hours_start_colombo?: number;
  quiet_hours_end_colombo?: number;
}

export interface NotificationPrefOut {
  email_enabled?: boolean;
  in_app_enabled?: boolean;
  push_enabled?: boolean;
  digest_frequency?: string;
  remind_7_days?: boolean;
  remind_1_day?: boolean;
  alert_deadline_extension?: boolean;
  alert_new_matches?: boolean;
  quiet_hours_start_colombo?: number;
  quiet_hours_end_colombo?: number;
}

export interface OrganisationDetailOut {
  id: string;
  slug: string;
  name: string;
  org_type: string;
  website_url?: string | null;
  logo_url?: string | null;
  verification_status: string;
  province_code?: string | null;
  district_code?: string | null;
  open_competitions_count?: number;
  description?: string | null;
  official_email_domain?: string | null;
  verified_at?: string | null;
  competitions?: Array<CompetitionCardOut>;
}

export interface OrganisationSummaryOut {
  id: string;
  slug: string;
  name: string;
  org_type: string;
  website_url?: string | null;
  logo_url?: string | null;
  verification_status: string;
  province_code?: string | null;
  district_code?: string | null;
  open_competitions_count?: number;
}

export interface OrganiserCreateIn {
  name: string;
  org_type?: string;
  description?: string | null;
  website_url?: string | null;
  official_email_domain?: string | null;
  province_code?: string | null;
  district_code?: string | null;
}

export interface OrganiserVerificationRequestIn {
  organisation_id: string;
  evidence_type?: string;
  evidence_url?: string | null;
  evidence_notes?: string | null;
}

export interface PaginatedCompetitionsOut {
  items: Array<CompetitionCardOut>;
  next_cursor?: string | null;
  total_count: number;
  facets?: Record<string, Record<string, number>>;
}

export interface PasswordResetConfirmIn {
  token: string;
  new_password: string;
}

export interface PasswordResetRequestIn {
  email: string;
}

export interface ProvinceOut {
  code: string;
  name_en: string;
  name_si: string;
  name_ta: string;
  open_count?: number;
}

export interface RegisterIn {
  email: string;
  password: string;
  full_name: string;
  role?: string;
}

export interface ReviewDecisionIn {
  decision: string;
  verification_level?: string;
  reviewer_notes?: string | null;
  overrides?: Record<string, unknown>;
}

export interface SaveCompetitionIn {
  competition_id: string;
  collection_id?: string | null;
  notes?: string | null;
}

export interface SearchSuggestOut {
  query: string;
  suggestions: Array<SearchSuggestionItem>;
  total_matches: number;
}

export interface SearchSuggestionItem {
  kind: string;
  id: string;
  slug: string;
  title: string;
  subtitle?: string | null;
}

export interface SourceWriteIn {
  name: string;
  org_type?: string;
  url: string;
  supported_categories?: Array<string>;
  discovery_method?: string;
  monitoring_frequency_hours?: number;
  is_enabled?: boolean;
}

export interface StatsOut {
  total_published: number;
  open_now: number;
  closing_soon: number;
  verified_organisers: number;
  verified_sources: number;
  updated_at: string;
}

export interface TrackingIn {
  status: string;
}

export interface UserMeOut {
  id: string;
  email: string;
  full_name: string;
  is_email_verified: boolean;
  preferred_locale: string;
  roles: Array<string>;
  profile?: UserProfileOut | null;
  notification_preferences?: NotificationPrefOut | null;
  csrf_token?: string | null;
}

export interface UserProfileIn {
  education_level?: string | null;
  al_stream?: string | null;
  institution_name?: string | null;
  interest_category_slugs?: Array<string>;
  preferred_formats?: Array<string>;
  province_code?: string | null;
  district_code?: string | null;
  age?: number | null;
  onboarding_completed?: boolean | null;
}

export interface UserProfileOut {
  education_level?: string | null;
  al_stream?: string | null;
  institution_name?: string | null;
  interest_category_slugs?: Array<string>;
  preferred_formats?: Array<string>;
  province_code?: string | null;
  district_code?: string | null;
  age?: number | null;
  onboarding_completed?: boolean;
}

export interface ValidationError {
  loc: Array<string | number>;
  msg: string;
  type: string;
  input?: unknown;
  ctx?: Record<string, unknown>;
}
