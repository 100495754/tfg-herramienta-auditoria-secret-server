// src/services/api/exports.ts

import type {
  AcknowledgeAlertRequest,
  AlertItemResponse,
  AlertsListResponse,
  BackendLogItem,
  BlacklistItemResponse,
  BlacklistListResponse,
  ChartDataResponse,
  CreateListEntryRequest,
  CreateRuleRequest,
  CreateUserRequest,
  DashboardStatsResponse,
  FetchLogsParams,
  FrequencyAccessResponse,
  HealthResponse,
  LogsSearchResponse,
  ModelRetrainResponse,
  ModelStatusResponse,
  PurgeResponse,
  RecentActivityResponse,
  RetentionResponse,
  RuleItemResponse,
  RulesListResponse,
  RulesSummaryResponse,
  SystemEventsListResponse,
  UpdateRuleRequest,
  UserItemResponse,
  UsersListResponse,
  WhitelistItemResponse,
  WhitelistListResponse,
} from "./interfaces";
import { BASE_URL, fetchBlobFromApi, fetchFromApi, fetchFromApiWithMethod, fetchLogsRequest } from "./helpers";

export async function fetchDashboardStats(): Promise<DashboardStatsResponse> {
  return fetchFromApi<DashboardStatsResponse>("/api/v1/stats");
}

export async function fetchRiskTrend(): Promise<ChartDataResponse> {
  return fetchFromApi<ChartDataResponse>("/api/v1/charts/risk-trend");
}

export async function fetchRiskCategory(): Promise<ChartDataResponse> {
  return fetchFromApi<ChartDataResponse>("/api/v1/charts/risk-category");
}

export async function fetchFrequencyAccess(): Promise<FrequencyAccessResponse> {
  return fetchFromApi<FrequencyAccessResponse>("/api/v1/charts/frequency-access");
}

export async function fetchRecentActivity(): Promise<RecentActivityResponse> {
  return fetchFromApi<RecentActivityResponse>("/api/v1/tables/recent-activity");
}

export async function fetchSystemHealth(): Promise<HealthResponse> {
  return fetchFromApi<HealthResponse>("/api/v1/health");
}

export async function fetchLogs(
  params: FetchLogsParams = {}
): Promise<LogsSearchResponse> {
  return fetchLogsRequest(params);
}

export async function fetchRulesSummary(): Promise<RulesSummaryResponse> {
  return fetchFromApi<RulesSummaryResponse>("/api/v1/stats/rules/summary");
}

export async function fetchRulesList(): Promise<RulesListResponse> {
  return fetchFromApi<RulesListResponse>("/api/v1/config/rules");
}


export async function fetchModelStatus(): Promise<ModelStatusResponse> {
  return fetchFromApi<ModelStatusResponse>("/api/v1/models/status");
}

export async function fetchSystemEvents(limit = 20): Promise<SystemEventsListResponse> {
  return fetchFromApi<SystemEventsListResponse>(`/api/v1/system/events?limit=${limit}`);
}

  
export async function requestModelRetrain(): Promise<ModelRetrainResponse> {
  return fetchFromApiWithMethod<ModelRetrainResponse>("/api/v1/models/retrain", {
    method: "POST",
  });
}
  

export async function fetchUsersList(): Promise<UsersListResponse> {
  return fetchFromApi<UsersListResponse>("/api/v1/config/users");
}

export async function fetchWhitelist(): Promise<WhitelistListResponse> {
  return fetchFromApi<WhitelistListResponse>("/api/v1/config/whitelist");
}

export async function fetchBlacklist(): Promise<BlacklistListResponse> {
  return fetchFromApi<BlacklistListResponse>("/api/v1/config/blacklist");
}


export async function updateRule(
  ruleId: string,
  payload: UpdateRuleRequest
): Promise<RuleItemResponse> {
  return fetchFromApiWithMethod<RuleItemResponse>(`/api/v1/config/rules/${ruleId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function deleteRule(ruleId: string): Promise<{ message: string }> {
  return fetchFromApiWithMethod<{ message: string }>(`/api/v1/config/rules/${ruleId}`, {
    method: "DELETE",
  });
}

export async function createRule(
  payload: CreateRuleRequest
): Promise<RuleItemResponse> {
  return fetchFromApiWithMethod<RuleItemResponse>("/api/v1/config/rules", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

// ── Alerts ─────────────────────────────────────────────────

export async function fetchAlerts(
  status: string = "open"
): Promise<AlertsListResponse> {
  return fetchFromApi<AlertsListResponse>(`/api/v1/alerts?status=${status}`);
}

export async function acknowledgeAlert(
  alertId: string,
  payload: AcknowledgeAlertRequest
): Promise<AlertItemResponse> {
  return fetchFromApiWithMethod<AlertItemResponse>(
    `/api/v1/alerts/${alertId}`,
    { method: "PATCH", body: JSON.stringify(payload) }
  );
}

// ── Logs: detalle y export ──────────────────────────────────

export async function fetchLogById(
  logId: string
): Promise<{ data: BackendLogItem }> {
  return fetchFromApi<{ data: BackendLogItem }>(`/api/v1/logs/${logId}`);
}

export async function exportLogsCSV(params: FetchLogsParams = {}): Promise<Blob> {
  const queryParams: Record<string, string> = {};
  if (params.search_field) queryParams.search_field = params.search_field;
  if (params.search_value) queryParams.search_value = params.search_value;
  if (params.time_range) queryParams.time_range = params.time_range;
  return fetchBlobFromApi("/api/v1/logs/export", queryParams);
}

// ── Blacklist ───────────────────────────────────────────────

export async function createBlacklistEntry(
  payload: CreateListEntryRequest
): Promise<BlacklistItemResponse> {
  return fetchFromApiWithMethod<BlacklistItemResponse>(
    "/api/v1/config/blacklist",
    { method: "POST", body: JSON.stringify(payload) }
  );
}

export async function deleteBlacklistEntry(
  id: string
): Promise<{ message: string }> {
  return fetchFromApiWithMethod<{ message: string }>(
    `/api/v1/config/blacklist/${id}`,
    { method: "DELETE" }
  );
}

// ── Whitelist ───────────────────────────────────────────────

export async function createWhitelistEntry(
  payload: CreateListEntryRequest
): Promise<WhitelistItemResponse> {
  return fetchFromApiWithMethod<WhitelistItemResponse>(
    "/api/v1/config/whitelist",
    { method: "POST", body: JSON.stringify(payload) }
  );
}

export async function deleteWhitelistEntry(
  id: string
): Promise<{ message: string }> {
  return fetchFromApiWithMethod<{ message: string }>(
    `/api/v1/config/whitelist/${id}`,
    { method: "DELETE" }
  );
}

// ── Users ───────────────────────────────────────────────────

export async function createUser(
  payload: CreateUserRequest
): Promise<UserItemResponse> {
  return fetchFromApiWithMethod<UserItemResponse>("/api/v1/config/users", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

// ── Retention ───────────────────────────────────────────────

export async function applyRetention(
  retentionMonths: number
): Promise<RetentionResponse> {
  return fetchFromApiWithMethod<RetentionResponse>(
    "/api/v1/config/retention",
    { method: "PUT", body: JSON.stringify({ retention_months: retentionMonths }) }
  );
}

export async function purgeAllLogs(): Promise<PurgeResponse> {
  return fetchFromApiWithMethod<PurgeResponse>(
    "/api/v1/config/retention/purge",
    { method: "DELETE" }
  );
}

// ── 2FA ─────────────────────────────────────────────────────

export async function fetch2FAStatus(): Promise<{ totp_enabled: boolean }> {
  return fetchFromApi<{ totp_enabled: boolean }>("/auth/2fa/status");
}

export async function setup2FA(): Promise<{ secret: string; qr_image_base64: string }> {
  return fetchFromApiWithMethod<{ secret: string; qr_image_base64: string }>(
    "/auth/2fa/setup",
    { method: "POST" }
  );
}

export async function enable2FA(secret: string, code: string): Promise<{ message: string }> {
  return fetchFromApiWithMethod<{ message: string }>("/auth/2fa/enable", {
    method: "POST",
    body: JSON.stringify({ secret, code }),
  });
}

export async function disable2FA(code: string): Promise<{ message: string }> {
  return fetchFromApiWithMethod<{ message: string }>("/auth/2fa/disable", {
    method: "POST",
    body: JSON.stringify({ code }),
  });
}

export async function verify2FA(
  tempToken: string,
  code: string
): Promise<{ access_token: string; refresh_token: string; token_type: string }> {
  const response = await fetch(`${BASE_URL}/auth/2fa/verify`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ temp_token: tempToken, code }),
  });

  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({}));
    throw new Error(errorBody?.detail ?? `Error ${response.status}`);
  }

  return response.json();
}