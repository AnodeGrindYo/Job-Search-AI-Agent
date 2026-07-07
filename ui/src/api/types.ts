/**
 * API contract types.
 *
 * Request payloads mirror the FastAPI Pydantic models (openapi.json).
 * Response resources are typed with the fields the UI consumes; the backend
 * returns plain dicts, so every resource keeps an open index signature.
 */

export type ApiRecord = Record<string, unknown>;

/** Generic open resource: known fields + anything else the API adds. */
export interface Loose {
  [key: string]: unknown;
}

// ---------------------------------------------------------------------------
// Auth & onboarding
// ---------------------------------------------------------------------------

export interface Me extends Loose {
  user_id: number;
  email: string | null;
  display_name: string | null;
  is_admin: boolean;
  is_local_dev: boolean;
  auth_mode: "local_dev" | "bearer_token";
  onboarding_complete: boolean | null;
  automation_allowed: boolean | null;
  next_wizard_step: string | null;
  profile_display_name: string | null;
  consent_automation_send: boolean | null;
}

export interface AssistantLinkAction extends Loose {
  to: string;
  label: string;
  description?: string | null;
}

export interface AssistantWidget extends Loose {
  type:
    | "links"
    | "journey"
    | "cv_start"
    | "cv_import"
    | "profile_preferences"
    | "onboarding_checklist"
    | "clarification_tasks"
    | "overview"
    | "openings"
    | "companies"
    | "applications"
    | "autopilot"
    | "analytics";
  title?: string | null;
  icon?: string | null;
  status?: string | null;
  summary?: string | null;
  note?: string | null;
  facts?: Array<{ label: string; value: string }> | null;
  actions?: AssistantLinkAction[] | null;
}

export interface AssistantReply extends Loose {
  reply: string;
  suggestions: string[];
  widgets: AssistantWidget[];
}

export interface AutomationGate extends Loose {
  allowed: boolean;
  reason: string | null;
  missing_steps: string[];
  missing_consents: string[];
}

export interface AuthOnboarding extends Loose {
  user_id: number;
  step_identity_done: boolean;
  step_profile_done: boolean;
  step_consent_done: boolean;
  is_complete: boolean;
  next_step: string | null;
  wizard_completed_at: string | null;
  automation_gate: AutomationGate;
  profile: Loose;
  consent: Loose;
}

export interface OnboardingProgress extends Loose {
  completed_steps: number[];
  current_step: number;
  profile_complete: boolean;
  language?: string | null;
  profile: Loose;
}

export interface OnboardingStepResult extends Loose {
  step: number;
  language: string;
  structured: Loose;
  completed_steps: number[];
  current_step: number;
  profile_complete: boolean;
}

export interface ClarificationTask extends Loose {
  id: number;
  user_id: number;
  clarification_key: string;
  question: string;
  target_field: string;
  reason: string;
  application_ids: number[];
  blocker_count: number;
  reusable: boolean;
  sensitive: boolean;
  status: string;
  answer_value?: string | null;
  answer_source?: string | null;
  evidence_json?: string | null;
  created_at: string;
  updated_at: string;
  answered_at?: string | null;
}

export interface ClarificationTasksResponse extends Loose {
  status: string;
  count: number;
  tasks: ClarificationTask[];
}

export interface ClarificationTaskAnswerResult extends Loose {
  task: ClarificationTask;
  profile_updates: Record<string, string>;
}

// ---------------------------------------------------------------------------
// Candidate profile & CV
// ---------------------------------------------------------------------------

export interface ProfilePayload {
  first_name?: string | null;
  last_name?: string | null;
  onsite_zones?: string[] | null;
  remote_level?: string | null;
  min_salary?: number | null;
  max_salary?: number | null;
  salary_currency?: string | null;
  skills_required?: string[] | null;
  skills_nice_to_have?: string[] | null;
  blacklisted_companies?: string[] | null;
  blacklisted_sectors?: string[] | null;
  blacklisted_keywords?: string[] | null;
  portfolio_url?: string | null;
  linkedin_url?: string | null;
}

export interface CVProfilePayload {
  headline?: string | null;
  summary?: string | null;
  target_roles?: string[] | null;
  core_skills?: string[] | null;
  experiences?: ApiRecord[] | null;
  education_entries?: ApiRecord[] | null;
  languages?: ApiRecord[] | null;
  certifications?: ApiRecord[] | null;
  projects?: ApiRecord[] | null;
}

export interface CVImportPayload {
  cv_text: string;
  overwrite?: boolean;
  skip_llm?: boolean;
  model?: string | null;
  confirm?: boolean;
  /** Model-free extraction (no LLM call): name/email/phone/skills only. */
  degraded?: boolean;
}

export interface DiplomaResearchPayload {
  dry_run?: boolean;
  model?: string | null;
  confirm?: boolean;
}

export interface CVGeneratePayload {
  opening_id: number;
  template?: string;
  language?: string;
}

export interface GithubTokenPayload {
  github_username: string;
  github_token: string;
}

export interface GithubExtractPayload {
  username?: string | null;
  token?: string | null;
  max_repos?: number;
}

// ---------------------------------------------------------------------------
// Openings / companies / applications
// ---------------------------------------------------------------------------

export interface Opening extends Loose {
  id: number;
  title?: string;
  company_name?: string | null;
  company_id?: number | null;
  url?: string | null;
  location?: string | null;
  remote_type?: string | null;
  contract_type?: string | null;
  salary_range?: string | null;
  description?: string | null;
  relevance_score?: number | null;
  status?: string | null;
  source_name?: string | null;
}

export interface Company extends Loose {
  id: number;
  name?: string;
  canonical_name?: string | null;
  domain?: string | null;
  company_type?: string | null;
  sector?: string | null;
  headquarters_city?: string | null;
  careers_url?: string | null;
  ats_type?: string | null;
  spontaneous_application_possible?: boolean | null;
  spontaneous_application_url?: string | null;
  spontaneous_application_email?: string | null;
  fit_score?: number | null;
  priority_score?: number | null;
  notes?: string | null;
  has_intelligence?: boolean;
  openings_count?: number;
  applications_count?: number;
}

export interface CompanyUpdatePayload {
  name?: string | null;
  canonical_name?: string | null;
  domain?: string | null;
  company_type?: string | null;
  sector?: string | null;
  size_band?: string | null;
  headquarters_city?: string | null;
  has_toulouse_presence?: boolean | null;
  careers_url?: string | null;
  ats_type?: string | null;
  spontaneous_application_possible?: boolean | null;
  spontaneous_application_url?: string | null;
  spontaneous_application_email?: string | null;
  best_positioning_angle?: string | null;
  secondary_positioning_angle?: string | null;
  fit_score?: number | null;
  priority_score?: number | null;
  notes?: string | null;
}

export interface CompanyBatchBuildPayload {
  company_id?: number | null;
  canonical_name?: string | null;
  only_missing?: boolean;
  limit?: number | null;
  skip_llm?: boolean;
  confirm?: boolean;
}

export interface CompanyBatchHarvestPayload {
  company_id?: number | null;
  canonical_name?: string | null;
  only_missing?: boolean;
  limit?: number | null;
  max_pages_per_company?: number;
  include_opening_urls?: boolean;
  include_source_urls?: boolean;
  dry_run?: boolean;
  confirm?: boolean;
}

export interface CompanyRecrawlPayload {
  max_pages_per_company?: number;
  include_opening_urls?: boolean;
  include_source_urls?: boolean;
  skip_llm?: boolean;
  dry_run?: boolean;
}

export interface CompanyImportPayload {
  rows: ApiRecord[];
  name_col?: string;
  city_col?: string | null;
  type_col?: string | null;
  url_col?: string | null;
  default_city?: string;
  default_type?: string;
  register_sources?: boolean;
}

export interface Application extends Loose {
  id: number;
  status?: string | null;
  channel?: string | null;
  application_date?: string | null;
  notes?: string | null;
  company_id?: number | null;
  company_name?: string | null;
  opening_id?: number | null;
  opening_title?: string | null;
  cover_letter_body?: string | null;
  message_version?: string | null;
  cv_version?: string | null;
  next_followup_at?: string | null;
  result?: string | null;
}

export interface ApplicationCreatePayload {
  opening_id?: number | null;
  company_id?: number | null;
  application_date?: string | null;
  channel?: string | null;
  status?: string;
  notes?: string | null;
  cv_version?: string | null;
  message_version?: string | null;
  next_followup_at?: string | null;
  result?: string | null;
}

export interface ApplicationPatchPayload {
  status?: string | null;
  application_date?: string | null;
  channel?: string | null;
  notes?: string | null;
}

export interface ApplicationLetterPayload {
  message_version?: string | null;
  cover_letter_body?: string | null;
  notes?: string | null;
}

export interface FollowupPayload {
  channel?: string;
  message_body?: string | null;
}

// ---------------------------------------------------------------------------
// Forms (ATS)
// ---------------------------------------------------------------------------

export interface FormAnalyzePayload {
  html: string;
  source_url: string;
  platform?: string;
  form_name?: string | null;
  persist?: boolean;
}

export interface FormAnalyzeUrlPayload {
  source_url: string;
  platform?: string;
  form_name?: string | null;
  persist?: boolean;
  confirm_network_access?: boolean;
}

export interface FormFillPlanPayload {
  template_id?: number | null;
  form_signature?: string | null;
  html?: string | null;
  source_url?: string | null;
  platform?: string;
  form_name?: string | null;
  cv_document_id?: number | null;
}

// ---------------------------------------------------------------------------
// Learning feedback
// ---------------------------------------------------------------------------

export interface LearningFeedbackCreatePayload {
  application_id: number;
  outcome: string;
  outcome_at?: string | null;
  source?: string;
  cv_document_id?: number | null;
  channel?: string | null;
  template?: string | null;
  contact_used?: string | null;
  score?: number | null;
  notes?: string | null;
}

// ---------------------------------------------------------------------------
// Sources & discovery
// ---------------------------------------------------------------------------

export interface Source extends Loose {
  id: number;
  source_name?: string;
  source_type?: string | null;
  root_url?: string | null;
  access_mode?: string | null;
  parser_name?: string | null;
  status?: string | null;
  success_rate?: number | null;
  openings_count?: number;
  last_checked_at?: string | null;
  notes?: string | null;
}

export interface SourceCreatePayload {
  source_name: string;
  source_type: string;
  root_url?: string | null;
  access_mode?: string | null;
  query_template?: string | null;
  parser_name?: string | null;
  status?: string;
  notes?: string | null;
}

export type SourceUpdatePayload = Partial<SourceCreatePayload>;

export interface SourceCrawlPayload {
  dry_run?: boolean;
  enable_llm_extraction?: boolean;
  page_limit?: number | null;
  links_per_page_limit?: number | null;
}

export interface SourcePlanningPayload {
  crawl_priority?: string | null;
  source_classification?: string | null;
  target_page_type?: string | null;
  target_scope?: string | null;
  parser_strategy?: string | null;
  pagination_expectation?: string | null;
  notes?: string[] | null;
  todos?: string[] | null;
}

export interface SourceCandidate extends Loose {
  id: number;
  domain?: string | null;
  url?: string | null;
  source_type_candidate?: string | null;
  confidence?: number | null;
  llm_score?: number | null;
  is_promotable?: boolean;
  promoted?: boolean;
  rejected?: boolean;
  review_status?: string | null;
  review_notes?: string | null;
  reasons?: unknown;
}

export interface CandidateReviewPayload {
  review_status: string;
  review_notes?: string | null;
}

export interface BulkPromotePayload {
  promotable_only?: boolean;
  min_confidence?: number | null;
  min_llm_score?: number | null;
  source_type_candidate?: string | null;
  limit?: number | null;
  dry_run?: boolean;
}

export interface CrawlRunPayload {
  source_id?: number | null;
  source_name?: string | null;
  source_type?: string | null;
  status?: string | null;
  access_mode?: string | null;
  max_sources?: number | null;
  page_limit?: number | null;
  links_per_page_limit?: number | null;
  dry_run?: boolean;
  enable_llm_extraction?: boolean;
  confirm_network_access?: boolean;
}

export interface ActiveDiscoveryPayload {
  query_seeds?: string[] | null;
  model?: string;
  limit_queries?: number | null;
  max_results_per_query?: number;
  min_relevance?: number;
  dry_run?: boolean;
  confirm_network_access?: boolean;
  confirm_llm_usage?: boolean;
}

export interface ExpandRegistryPayload {
  source_id?: number | null;
  source_type?: string | null;
  status?: string | null;
  limit_sources?: number | null;
  limit_pages_per_source?: number | null;
  limit_links_per_page?: number | null;
  min_confidence?: number;
  include_external_domains?: boolean;
  dry_run?: boolean;
  skip_existing_root_urls?: boolean;
  confirm_network_access?: boolean;
}

export interface HarvestDiscoveryPayload {
  seed_urls?: string[];
  source_ids?: number[];
  source_type?: string | null;
  limit_sources?: number | null;
  limit_pages?: number | null;
  limit_links_per_page?: number | null;
  min_confidence?: number;
  include_external_domains?: boolean;
  dry_run?: boolean;
  confirm_network_access?: boolean;
}

// ---------------------------------------------------------------------------
// Workflow & command center
// ---------------------------------------------------------------------------

export const WORKFLOW_STEPS = [
  "seed_discovery",
  "source_expansion",
  "candidate_promotion",
  "crawl_openings",
  "qualification",
  "cv_generation",
  "company_evidence_harvest",
  "company_intelligence",
  "candidate_generation",
  "auto_apply",
  "followup_dispatch",
  "response_detection",
  "master_tracker_refresh",
  "sheets_sync",
] as const;

export type WorkflowStepName = (typeof WORKFLOW_STEPS)[number];

export interface WorkflowControlPayload {
  once?: boolean;
  max_cycles?: number | null;
  sleep_seconds?: number;
  continue_on_error?: boolean;
  dry_run?: boolean;
  spreadsheet_id?: string | null;
  worksheet_name?: string | null;
  max_sources_expand?: number | null;
  max_candidate_promotions?: number | null;
  max_sources_crawl?: number | null;
  max_cv_generations?: number | null;
  max_companies_harvest?: number | null;
  max_companies_intelligence?: number | null;
  max_motivation_letters?: number | null;
  page_limit?: number | null;
  links_per_page_limit?: number | null;
  min_confidence?: number;
}

export interface WorkflowStepPayload extends WorkflowControlPayload {
  step_name: WorkflowStepName;
}

export interface WorkflowStatus extends Loose {
  state?: string;
  running?: boolean;
  pid?: number | null;
  current_step?: string | null;
  stop_requested?: boolean;
}

export interface WorkflowRun extends Loose {
  id: number;
  workflow_name?: string;
  status?: string;
  started_at?: string | null;
  finished_at?: string | null;
  dry_run?: boolean;
  error?: string | null;
  steps?: Loose[];
}

export interface GenerateLettersPayload {
  dry_run?: boolean;
  limit?: number | null;
  model?: string | null;
  confirm_llm_usage?: boolean;
}

export interface QualificationRunPayload {
  dry_run?: boolean;
}

export interface GameConsent extends Loose {
  automation_permission?: boolean;
  send_permission?: boolean;
  real_data_permission?: boolean;
}

export interface GameSession extends Loose {
  first_launch?: boolean;
  mode?: string;
}

// ---------------------------------------------------------------------------
// Sheets & exports
// ---------------------------------------------------------------------------

export interface SheetsConfirmations {
  confirm_sheets_write?: boolean;
  confirm_sqlite_source_of_truth?: boolean;
}

export interface OpeningToSheetPayload extends SheetsConfirmations {
  opening_id: number;
  spreadsheet_id: string;
  status?: string;
  notes?: string | null;
  channel?: string | null;
  applications_worksheet?: string;
  sync_openings?: boolean;
  openings_worksheet?: string;
}

export interface CompanyToSheetPayload extends SheetsConfirmations {
  company_id: number;
  spreadsheet_id: string;
  status?: string;
  notes?: string | null;
  channel?: string | null;
  applications_worksheet?: string;
  sync_openings?: boolean;
  openings_worksheet?: string;
}

export interface RefreshToSheetsPayload extends SheetsConfirmations {
  spreadsheet_id: string;
  openings_worksheet?: string;
  applications_worksheet?: string;
}

export interface InitSheetPayload extends SheetsConfirmations {
  spreadsheet_id?: string | null;
  title?: string | null;
  worksheet_name?: string | null;
  confirm_personal_data_export?: boolean;
}

export interface SheetSyncPayload extends SheetsConfirmations {
  spreadsheet_id: string;
  worksheet_name?: string | null;
  confirm_personal_data_export?: boolean;
  status?: string | null;
  limit?: number | null;
}

export interface ProofPackPayload {
  output_dir?: string | null;
  company_id?: number | null;
  canonical_name?: string | null;
  status?: string | null;
  row_type?: string | null;
  only_actionable?: boolean;
  only_needs_review?: boolean;
  limit?: number | null;
  include_json?: boolean;
  include_csv?: boolean;
  confirm_personal_data_export?: boolean;
}

// ---------------------------------------------------------------------------
// Interview
// ---------------------------------------------------------------------------

export interface InterviewSchedulePayload {
  application_id?: number | null;
  opening_id?: number | null;
  company_id?: number | null;
  scheduled_at?: string | null;
  interview_type?: string;
  notes?: string | null;
}

export interface InterviewSession extends Loose {
  id: number;
  interview_type?: string | null;
  scheduled_at?: string | null;
  status?: string | null;
  company_name?: string | null;
  opening_title?: string | null;
  notes?: string | null;
}

// ---------------------------------------------------------------------------
// Realtime
// ---------------------------------------------------------------------------

export const WS_CHANNELS = [
  "workflow",
  "discovery",
  "intelligence",
  "applications",
  "interviews",
  "learning",
  "game",
] as const;

export type WsChannel = (typeof WS_CHANNELS)[number];

export interface WsEvent {
  type: string;
  channel?: WsChannel;
  data?: Loose;
  [key: string]: unknown;
}
