// Typed client for the Governed Financial Analysis Agent backend.
//
// Every mutating/reading call under /api/* must carry an X-Session-Id header
// (generated client-side and persisted in localStorage) and a fresh
// X-Correlation-Id header. /health/* calls carry neither.
//
// See CLAUDE.md section 8 (zero-hallucination output contract) and section 9
// (governance gate) for why the shapes below are kept field-for-field
// faithful to app/api/schemas.py -- dropping or renaming a field here would
// silently hide evidence from the UI.

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

const SESSION_STORAGE_KEY = "gfa_session_id";

export function getSessionId(): string {
  if (typeof window === "undefined") return "";
  let id = window.localStorage.getItem(SESSION_STORAGE_KEY);
  if (!id) {
    id = crypto.randomUUID();
    window.localStorage.setItem(SESSION_STORAGE_KEY, id);
  }
  return id;
}

export function resetSession(): void {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(SESSION_STORAGE_KEY);
}

export class ApiError extends Error {
  status: number;
  errorCode?: string;
  correlationId?: string;

  constructor(status: number, message: string, errorCode?: string, correlationId?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.errorCode = errorCode;
    this.correlationId = correlationId;
  }
}

export function isGovernanceRequiredError(err: unknown): boolean {
  return err instanceof ApiError && err.errorCode === "governance_profile_not_selected";
}

async function request<T>(
  path: string,
  init: RequestInit = {},
  options: { isFormData?: boolean; skipSessionHeaders?: boolean } = {}
): Promise<T> {
  const headers: Record<string, string> = {};
  if (!options.skipSessionHeaders) {
    headers["X-Session-Id"] = getSessionId();
    headers["X-Correlation-Id"] = crypto.randomUUID();
  }
  if (!options.isFormData && init.body !== undefined) {
    headers["Content-Type"] = "application/json";
  }

  let res: Response;
  try {
    res = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: { ...headers, ...(init.headers as Record<string, string> | undefined) },
    });
  } catch (networkErr) {
    throw new ApiError(
      0,
      `Could not reach the API at ${API_BASE_URL}${path}. Is the backend running? (${
        networkErr instanceof Error ? networkErr.message : String(networkErr)
      })`,
      "network_error"
    );
  }

  if (!res.ok) {
    let errorCode: string | undefined;
    let message = res.statusText || `Request failed with status ${res.status}`;
    let correlationId: string | undefined;
    try {
      const data = await res.json();
      const detail = data?.detail ?? data;
      if (detail && typeof detail === "object") {
        errorCode = detail.error_code;
        message = detail.message ?? message;
        correlationId = detail.correlation_id;
      }
    } catch {
      // response body was not JSON; keep the default message
    }
    throw new ApiError(res.status, message, errorCode, correlationId);
  }

  if (res.status === 204) return undefined as unknown as T;
  const text = await res.text();
  if (!text) return undefined as unknown as T;
  return JSON.parse(text) as T;
}

// ---------------------------------------------------------------------------
// Types (kept field-for-field in sync with app/api/schemas.py)
// ---------------------------------------------------------------------------

export interface HealthResponse {
  status: string;
}

export interface GovernanceProfileOption {
  profile_key: string;
  label: string;
  data_residency: string;
  retention_days: number;
  requires_human_approval_for_export: boolean;
  notes: string;
}

export interface GovernanceProfileResponse {
  profile_key: string;
  label: string;
  selected_at: string | null;
}

export type FileProcessingStatus =
  | "queued"
  | "scanning"
  | "validating"
  | "extracting"
  | "ready"
  | "warning"
  | "rejected";

export interface FileStatusResponse {
  id: string;
  original_filename: string;
  sanitized_filename: string;
  extension: string;
  mime_type: string;
  size_bytes: number;
  status: FileProcessingStatus | string;
  status_reasons: string[];
  is_duplicate_of: string | null;
  uploaded_at: string;
  extraction_quality: string | null;
  statement_types: string[];
  periods: string[];
  entities: string[];
  currencies: string[];
}

export interface FactResponse {
  entity: string;
  statement_type: string;
  account: string;
  canonical_account: string | null;
  period: string;
  scenario: string;
  currency: string;
  unit: string;
  amount: string;
  source_filename: string;
  sheet_or_page: string;
  cell_or_row: string;
}

export interface KpiInputResponse {
  name: string;
  account: string;
  value: string;
  source: string;
}

export interface KpiResponse {
  key: string;
  label: string;
  formula: string;
  period: string;
  scenario: string;
  currency: string | null;
  unit: string | null;
  value: string | null;
  status: "computed" | "not_computable" | string;
  rounding: string;
  inputs: KpiInputResponse[];
  missing: string[];
  registry_version: string;
}

export interface ReconciliationResponse {
  name: string;
  status: "passed" | "warning" | "blocked" | "not_applicable" | string;
  detail: string;
  difference: string | null;
  sources: string[] | null;
}

export interface GateResponse {
  gate: string;
  status: "passed" | "warning" | "blocked" | string;
  reasons: string[];
}

export interface AnalysisRequest {
  period: string;
  prior_period?: string | null;
  entity?: string | null;
}

export interface AnalysisResponse {
  id: string;
  period: string;
  prior_period: string | null;
  entity: string | null;
  kpis: KpiResponse[];
  reconciliation: ReconciliationResponse[];
  validation_status: "passed" | "warning" | "blocked" | string;
  gate_results: GateResponse[];
  cross_file_conflicts: string[];
  created_at: string;
}

export interface VarianceRequest {
  period: string;
  actual_scenario?: string;
  baseline_scenario?: string;
  entity?: string | null;
}

export interface VarianceResponse {
  account: string;
  period: string;
  actual_scenario: string;
  baseline_scenario: string;
  actual_value: string | null;
  baseline_value: string | null;
  absolute_variance: string | null;
  percentage_variance: string | null;
  direction_label: "favorable" | "unfavorable" | "neutral" | string;
  status: string;
  missing: string[];
  actual_source: string | null;
  baseline_source: string | null;
}

export interface ForecastRequest {
  canonical_account: string;
  horizon: number;
  method?: string;
  season_length?: number | null;
  entity?: string | null;
  scenario?: string;
}

export interface ForecastRowResponse {
  period_offset: number;
  point_estimate: number;
  lower_80pct: number;
  upper_80pct: number;
}

export interface ForecastResponse {
  method: string;
  baseline_method: string;
  training_periods: string[];
  horizon: number;
  forecast: ForecastRowResponse[];
  backtest_mae: number | null;
  backtest_mape: number | null;
  backtest_folds: number;
  limitations: string[];
  status: string;
}

export interface AnomalyRequest {
  canonical_account: string;
  entity?: string | null;
  scenario?: string;
}

export interface AnomalyResponse {
  account: string;
  period: string;
  value: number;
  method: string;
  magnitude: number;
  reason: string;
  confidence: string;
  source: string;
  status: string;
}

export interface QuestionRequest {
  question: string;
  entity?: string | null;
  scenario?: string;
}

export interface CitationResponse {
  text: string;
}

export interface AnswerResponse {
  status: "answered" | "abstained" | string;
  answer_text: string;
  citations: CitationResponse[];
  formula: string | null;
  inputs: Record<string, unknown>[];
  validation_status: string;
  confidence: string;
  missing: string[];
  verified: boolean;
  verification_issues: string[];
}

export interface ExportRequest {
  analysis_id: string;
  human_reviewed: boolean;
}

export interface ExportResponse {
  filename: string;
  download_url: string;
}

export interface AuditEntryResponse {
  timestamp: string;
  action: string;
  actor: string;
  correlation_id: string;
  detail: Record<string, unknown>;
}

// ---------------------------------------------------------------------------
// Client
// ---------------------------------------------------------------------------

export const api = {
  health: {
    live: () => request<HealthResponse>("/health/live", {}, { skipSessionHeaders: true }),
    ready: () => request<HealthResponse>("/health/ready", {}, { skipSessionHeaders: true }),
  },
  governance: {
    listProfiles: () => request<GovernanceProfileOption[]>("/api/governance/profiles"),
    getCurrent: () => request<GovernanceProfileResponse>("/api/governance/profile"),
    select: (profile_key: string) =>
      request<GovernanceProfileResponse>("/api/governance/profile", {
        method: "POST",
        body: JSON.stringify({ profile_key }),
      }),
  },
  files: {
    upload: (files: File[]) => {
      const fd = new FormData();
      files.forEach((f) => fd.append("files", f));
      return request<FileStatusResponse[]>(
        "/api/files",
        { method: "POST", body: fd },
        { isFormData: true }
      );
    },
    list: () => request<FileStatusResponse[]>("/api/files"),
    status: (fileId: string) => request<FileStatusResponse>(`/api/files/${encodeURIComponent(fileId)}/status`),
  },
  facts: {
    list: () => request<FactResponse[]>("/api/facts"),
  },
  analysis: {
    run: (body: AnalysisRequest) =>
      request<AnalysisResponse>("/api/analysis", { method: "POST", body: JSON.stringify(body) }),
    get: (analysisId: string) => request<AnalysisResponse>(`/api/results/${encodeURIComponent(analysisId)}`),
  },
  variance: {
    run: (body: VarianceRequest) =>
      request<VarianceResponse[]>("/api/variance", { method: "POST", body: JSON.stringify(body) }),
  },
  forecast: {
    run: (body: ForecastRequest) =>
      request<ForecastResponse>("/api/forecast", { method: "POST", body: JSON.stringify(body) }),
  },
  anomalies: {
    run: (body: AnomalyRequest) =>
      request<AnomalyResponse[]>("/api/anomalies", { method: "POST", body: JSON.stringify(body) }),
  },
  questions: {
    ask: (body: QuestionRequest) =>
      request<AnswerResponse>("/api/questions", { method: "POST", body: JSON.stringify(body) }),
  },
  exports: {
    create: (body: ExportRequest) =>
      request<ExportResponse>("/api/exports", { method: "POST", body: JSON.stringify(body) }),
    downloadHref: (downloadUrl: string) =>
      downloadUrl.startsWith("http") ? downloadUrl : `${API_BASE_URL}${downloadUrl}`,
  },
  audit: {
    list: () => request<AuditEntryResponse[]>("/api/audit"),
  },
};

// Known canonical account keys (app/finance/canonical_accounts.py). The
// backend normalizes any recognized source row label into one of these; only
// these keys participate in KPI/variance/forecast/anomaly calculations. This
// list is used to populate select inputs -- it is not invented, it mirrors
// the backend's registry so the UI never asks for an account the backend
// cannot resolve.
export const CANONICAL_ACCOUNT_KEYS = [
  "revenue",
  "cost_of_sales",
  "gross_profit",
  "operating_expenses",
  "depreciation_amortization",
  "ebitda",
  "ebit",
  "interest_expense",
  "tax_expense",
  "net_income",
  "cash",
  "marketable_securities",
  "receivables",
  "current_assets",
  "total_assets",
  "current_liabilities",
  "total_liabilities",
  "interest_bearing_debt",
  "equity",
  "cash_beginning",
  "cash_ending",
  "operating_cash_flow",
] as const;
