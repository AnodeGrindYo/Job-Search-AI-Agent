export type WorkflowStartPreset = {
  max_cycles: number | null;
  sleep_seconds: number;
  continue_on_error: boolean;
  dry_run: boolean;
  spreadsheet_id: string | null;
  worksheet_name: string;
  max_sources_expand: number | null;
  max_candidate_promotions: number | null;
  max_sources_crawl: number | null;
  max_companies_harvest: number | null;
  max_companies_intelligence: number | null;
  max_motivation_letters: number | null;
  page_limit: number | null;
  links_per_page_limit: number | null;
  min_confidence: number;
};

export const DEFAULT_WORKFLOW_START_PRESET: WorkflowStartPreset = {
  max_cycles: null,
  sleep_seconds: 300,
  continue_on_error: false,
  dry_run: false,
  spreadsheet_id: null,
  worksheet_name: "master_tracker",
  max_sources_expand: null,
  max_candidate_promotions: null,
  max_sources_crawl: null,
  max_companies_harvest: null,
  max_companies_intelligence: null,
  max_motivation_letters: null,
  page_limit: null,
  links_per_page_limit: null,
  min_confidence: 0,
};

export const WORKFLOW_PRESET_STORAGE_KEY = "fastjobcrawler.workflowPreset";

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function coerceNullableInteger(value: unknown, fallback: number | null): number | null {
  if (value === null || value === undefined || value === "") {
    return null;
  }
  if (typeof value === "number" && Number.isInteger(value) && value >= 0) {
    return value;
  }
  if (typeof value === "string") {
    const parsed = Number.parseInt(value, 10);
    if (Number.isInteger(parsed) && parsed >= 0) {
      return parsed;
    }
  }
  return fallback;
}

function coerceNumber(value: unknown, fallback: number): number {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }
  if (typeof value === "string" && value.trim() !== "") {
    const parsed = Number.parseFloat(value);
    if (Number.isFinite(parsed)) {
      return parsed;
    }
  }
  return fallback;
}

function coerceBoolean(value: unknown, fallback: boolean): boolean {
  return typeof value === "boolean" ? value : fallback;
}

function coerceString(value: unknown, fallback: string): string {
  return typeof value === "string" && value.trim() !== "" ? value.trim() : fallback;
}

export function sanitizeWorkflowStartPreset(
  value: unknown,
  defaults: WorkflowStartPreset = DEFAULT_WORKFLOW_START_PRESET,
): WorkflowStartPreset {
  if (!isRecord(value)) {
    return { ...defaults };
  }

  const minConfidence = coerceNumber(value.min_confidence, defaults.min_confidence);
  return {
    max_cycles: coerceNullableInteger(value.max_cycles, defaults.max_cycles),
    sleep_seconds: Math.max(0, coerceNumber(value.sleep_seconds, defaults.sleep_seconds)),
    continue_on_error: coerceBoolean(value.continue_on_error, defaults.continue_on_error),
    dry_run: coerceBoolean(value.dry_run, defaults.dry_run),
    spreadsheet_id:
      typeof value.spreadsheet_id === "string" && value.spreadsheet_id.trim() !== ""
        ? value.spreadsheet_id.trim()
        : null,
    worksheet_name: coerceString(value.worksheet_name, defaults.worksheet_name),
    max_sources_expand: coerceNullableInteger(
      value.max_sources_expand,
      defaults.max_sources_expand,
    ),
    max_candidate_promotions: coerceNullableInteger(
      value.max_candidate_promotions,
      defaults.max_candidate_promotions,
    ),
    max_sources_crawl: coerceNullableInteger(
      value.max_sources_crawl,
      defaults.max_sources_crawl,
    ),
    max_companies_harvest: coerceNullableInteger(
      value.max_companies_harvest,
      defaults.max_companies_harvest,
    ),
    max_companies_intelligence: coerceNullableInteger(
      value.max_companies_intelligence,
      defaults.max_companies_intelligence,
    ),
    max_motivation_letters: coerceNullableInteger(
      value.max_motivation_letters,
      defaults.max_motivation_letters,
    ),
    page_limit: coerceNullableInteger(value.page_limit, defaults.page_limit),
    links_per_page_limit: coerceNullableInteger(
      value.links_per_page_limit,
      defaults.links_per_page_limit,
    ),
    min_confidence: Math.min(1, Math.max(0, minConfidence)),
  };
}

export function readWorkflowStartPreset(
  defaults: WorkflowStartPreset = DEFAULT_WORKFLOW_START_PRESET,
): WorkflowStartPreset {
  if (typeof window === "undefined") {
    return { ...defaults };
  }

  const raw = window.localStorage.getItem(WORKFLOW_PRESET_STORAGE_KEY);
  if (!raw) {
    return { ...defaults };
  }

  try {
    const parsed = JSON.parse(raw) as unknown;
    return sanitizeWorkflowStartPreset(parsed, defaults);
  } catch {
    return { ...defaults };
  }
}

export function saveWorkflowStartPreset(preset: WorkflowStartPreset): void {
  if (typeof window === "undefined") {
    return;
  }

  window.localStorage.setItem(
    WORKFLOW_PRESET_STORAGE_KEY,
    JSON.stringify(sanitizeWorkflowStartPreset(preset)),
  );
}
