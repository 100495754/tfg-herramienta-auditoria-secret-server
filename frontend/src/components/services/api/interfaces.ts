// src/services/api/interfaces.ts

// ── Stats ──────────────────────────────────────────────────

export interface MetricItem {
  value: number;
  trend_percentage: number;
  trend_direction: "up" | "down";
}

export interface DashboardMetrics {
  total_secret_accesses: MetricItem;
  anomalies_detected: MetricItem;
  out_of_hours_accesses: MetricItem;
  average_risk_score: MetricItem;
}

export interface DashboardStatsResponse {
  metrics: DashboardMetrics;
}

// ── Gráficas y Tablas ──────────────────────────────────────

export interface ChartDataResponse {
  last_updated: string;
  labels: string[];
  data: number[];
}

export interface FrequencyAccessResponse {
  widget_id: string;
  labels: string[];
  values: number[];
  last_updated: string;
}

export interface LogItem {
  time: string;
  actor: string;
  action: string;
  resource: string;
  risk: string;
}

export interface RecentActivityResponse {
  last_updated: string;
  logs: LogItem[];
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  refresh_token?: string;
}

// ── Health Check ───────────────────────────────────────────

export interface HealthServiceStatus {
  status: "ok" | "down";
  detail: string;
  latency_ms: number | null;
}

export interface HealthServiceDetail extends HealthServiceStatus {
  name: string;
  host: string;
  port: number;
  source?: string | null;
  timestamp?: string | null;
  metrics?: { cpu_percent: number; ram_percent: number; disk_percent: number } | null;
}

export interface HealthResponse {
  status: "ok" | "degraded" | "down";
  services: {
    mongo: HealthServiceDetail;
    rust: HealthServiceDetail;
    python: HealthServiceDetail;
  };
}

// ── Logs ───────────────────────────────────────────────────

export interface BackendLogUser {
  name?: string;
  id?: string;
  display_name?: string;
}

export interface BackendLogActor {
  user?: BackendLogUser;
  ip?: string;
}

export interface BackendLogEvent {
  code?: number;
  action?: string;
  severity?: number;
  category?: string;
  original_message?: string;
}

export interface BackendLogResource {
  type?: string;
  name?: string;
  id?: string;
}

export interface BackendLogAnalysis {
  risk_score?: number;
  is_anomaly?: boolean;
  features?: Record<string, unknown>;
}

export interface BackendLogItem {
  id: string;
  timestamp?: string;
  ingested_at?: string;
  actor?: BackendLogActor;
  event?: BackendLogEvent;
  resource?: BackendLogResource;
  analysis?: BackendLogAnalysis;
}

export interface LogsSearchResponse {
  page: number;
  limit: number;
  total: number;
  total_pages: number;
  filters: {
    page?: number;
    limit?: number;
    q?: string | null;
    severity?: number | null;
    start_date?: string | null;
    end_date?: string | null;
    last_days?: number | null;
    search_field?: string | null;
    search_value?: string | null;
    time_range?: string | null;
  };
  items: BackendLogItem[];
}

export interface FetchLogsParams {
  page?: number;
  limit?: number;
  q?: string;
  severity?: number;
  start_date?: string;
  end_date?: string;
  last_days?: number;
  search_field?: "actor" | "resource" | "action";
  search_value?: string;
  time_range?: "10m" | "30m" | "1h" | "6h" | "12h" | "24h" | "3d" | "7d";
}

// ── Rules Summary Stats ────────────────────────────────────

export interface SummaryMetricItem {
  label: string;
  value: string;
  subtitle?: string | null;
  trend_percentage?: number | null;
  trend_direction?: "up" | "down" | null;
}

export interface RulesSummaryMetrics {
  alerts_triggered_7d: SummaryMetricItem;
  active_rules: SummaryMetricItem;
  critical_risk_detected: SummaryMetricItem;
}

export interface RulesSummaryResponse {
  metrics: RulesSummaryMetrics;
}

export interface RuleItemResponse {
  id: string;
  rule_id?: string | null;
  name: string;
  field_to_check?: string | null;
  operator?: string | null;
  target_value?: string | number | boolean | string[] | null;
  risk_score?: number | null;
  enabled: boolean;
  hit_count: number;
  threshold?: number | null;
}

export interface RulesListResponse {
  total: number;
  items: RuleItemResponse[];
}

export interface CreateRuleRequest {
  name: string;
  enabled: boolean;
  risk_score: number;
  field_to_check: string;
  operator: string;
  target_value: string | number | boolean | string[];
  threshold?: number | null;
}

export interface UpdateRuleRequest {
  enabled?: boolean;
  threshold?: number | null;
}


export interface ModelStatusResponse {
  model_name: string;
  status: string;
  precision?: number | null;
  recall?: number | null;
  f1_score?: number | null;
  contamination?: number | null;
  n_estimators?: number | null;
  trained_at?: string | null;
  last_execution_at?: string | null;
  training_rows?: number | null;
  message?: string | null;
}

export interface SystemStatusSnapshot {
  cpu_percent: number;
  ram_percent: number;
  disk_percent: number;
}

export interface SystemEventItemResponse {
  id: string;
  timestamp: string;
  source: string;
  component: string;
  event_type: string;
  severity: "info" | "warning" | "critical";
  code: string;
  message: string;
  status: SystemStatusSnapshot;
  thresholds: Record<string, number>;
  dedupe_key?: string | null;
  dedupe_window_start?: string | null;
  metadata: Record<string, unknown>;
}

// Estructura real almacenada por recolector/analizador (subset de SystemEventItemResponse)
export interface RawSystemEventResponse {
  id: string;
  timestamp: string;
  source: string;
  component: string;
  event_type: string;
  severity: "info" | "warning" | "critical";
  code: string;
  message: string;
  status: SystemStatusSnapshot;
  thresholds: Record<string, number>;
  dedupe_key?: string | null;
  dedupe_window_start?: string | null;
  metadata: Record<string, unknown>;
}

export interface SystemEventsListResponse {
  limit: number;
  total: number;
  items: SystemEventItemResponse[];
}

export interface ModelRetrainResponse {
  message: string;
  status: string;
}

export interface UserItemResponse {
  id: string;
  username: string;
  role: string;
  email?: string | null;
  is_active?: boolean;
}

export interface UsersListResponse {
  total: number;
  items: UserItemResponse[];
}

export interface WhitelistItemResponse {
  id: string;
  entity_type: string;
  entity_value: string;
  reason?: string | null;
  is_active: boolean;
  created_by?: string | null;
  created_at?: string | null;
  expires_at?: string | null;
}

export interface WhitelistListResponse {
  total: number;
  items: WhitelistItemResponse[];
}


export interface BlacklistItemResponse {
  id: string;
  entity_type: string;
  entity_value: string;
  reason?: string | null;
  is_active: boolean;
  created_by?: string | null;
  created_at?: string | null;
  expires_at?: string | null;
}

export interface BlacklistListResponse {
  total: number;
  items: BlacklistItemResponse[];
}


// ── Alerts ─────────────────────────────────────────────────

export interface AlertItemResponse {
  id: string;
  timestamp?: string;
  actor?: BackendLogActor;
  event?: BackendLogEvent;
  resource?: BackendLogResource;
  analysis?: BackendLogAnalysis;
  status: 'open' | 'closed' | 'false_positive';
  feedback_comment?: string | null;
  resolved_at?: string | null;
}

export interface AlertsListResponse {
  total: number;
  items: AlertItemResponse[];
}

export interface AcknowledgeAlertRequest {
  status: 'closed' | 'false_positive';
  feedback_comment?: string;
}

// ── Config requests ────────────────────────────────────────

export interface CreateListEntryRequest {
  value: string;
  type: string;
  reason: string;
}

export interface CreateUserRequest {
  username: string;
  password: string;
  role: string;
  email?: string;
}

export interface RetentionResponse {
  retention_months: number;
}

export interface PurgeResponse {
  deleted_records: number;
  message: string;
}