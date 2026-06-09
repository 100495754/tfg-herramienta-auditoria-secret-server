
import type {
  FetchLogsParams,
  LogsSearchResponse,
  TokenResponse,
} from "./interfaces";

export const BASE_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8080";

// ── Helpers de sesión ──────────────────────────────────────

export function clearSession(): void {
  localStorage.removeItem("token");
  localStorage.removeItem("refresh_token");
}

export function saveSessionTokens(data: TokenResponse): void {
  localStorage.setItem("token", data.access_token);

  if (data.refresh_token) {
    localStorage.setItem("refresh_token", data.refresh_token);
  }
}

export function redirectToLogin(): void {
  if (window.location.pathname !== "/login") {
    window.location.replace("/login");
  }
}

export function isTokenExpired(token: string): boolean {
  try {
    const payloadBase64 = token.split(".")[1];

    if (!payloadBase64) return true;

    const normalized = payloadBase64.replace(/-/g, "+").replace(/_/g, "/");
    const payload = JSON.parse(atob(normalized));

    if (!payload.exp) return true;

    return payload.exp * 1000 <= Date.now();
  } catch {
    return true;
  }
}

export async function performAuthenticatedRequest(
  endpoint: string,
  token: string,
  init: RequestInit = {}
): Promise<Response> {
  const headers = new Headers(init.headers ?? {});

  if (!headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  headers.set("Authorization", `Bearer ${token}`);

  return fetch(`${BASE_URL}${endpoint}`, {
    ...init,
    headers,
  });
}

// ── Refresh Token ──────────────────────────────────────────

export async function fetchRefreshToken(): Promise<TokenResponse> {
  const refreshToken = localStorage.getItem("refresh_token");

  if (!refreshToken) {
    throw new Error("No hay refresh token guardado localmente");
  }

  const response = await fetch(`${BASE_URL}/auth/refresh`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ refresh_token: refreshToken }),
  });

  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({}));
    throw new Error(errorBody?.detail ?? `Error ${response.status}: Fallo al renovar sesión`);
  }

  const data: TokenResponse = await response.json();
  saveSessionTokens(data);
  return data;
}

// ── Helper genérico para GET autenticado ───────────────────

async function tryRefreshOrRedirect(): Promise<string> {
  try {
    const refreshed = await fetchRefreshToken();
    return refreshed.access_token;
  } catch (error) {
    clearSession();
    redirectToLogin();
    throw new Error("Sesión expirada");
  }
}

export async function fetchFromApi<T>(endpoint: string): Promise<T> {
  let token = localStorage.getItem("token");

  if (!token || isTokenExpired(token)) {
    token = await tryRefreshOrRedirect();
  }

  let response = await performAuthenticatedRequest(endpoint, token, {
    method: "GET",
  });

  if (response.status === 401) {
    token = await tryRefreshOrRedirect();

    response = await performAuthenticatedRequest(endpoint, token, {
      method: "GET",
    });
  }

  if (response.status === 401) {
    clearSession();
    redirectToLogin();
    throw new Error("Sesión expirada");
  }

  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({}));
    throw new Error(errorBody?.detail ?? `Error ${response.status}: ${response.statusText}`);
  }

  return response.json() as Promise<T>;
}

export async function fetchFromApiWithMethod<T>(
  endpoint: string,
  init: RequestInit = {}
): Promise<T> {
  let token = localStorage.getItem("token");

  if (!token || isTokenExpired(token)) {
    token = await tryRefreshOrRedirect();
  }

  let response = await performAuthenticatedRequest(endpoint, token, init);

  if (response.status === 401) {
    token = await tryRefreshOrRedirect();

    response = await performAuthenticatedRequest(endpoint, token, init);
  }

  if (response.status === 401) {
    clearSession();
    redirectToLogin();
    throw new Error("Sesión expirada");
  }

  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({}));
    throw new Error(errorBody?.detail ?? `Error ${response.status}: ${response.statusText}`);
  }

  return response.json() as Promise<T>;
}

// ── Helper para descargar ficheros (blob) ──────────────────

export async function fetchBlobFromApi(
  endpoint: string,
  queryParams: Record<string, string> = {}
): Promise<Blob> {
  let token = localStorage.getItem("token");

  if (!token || isTokenExpired(token)) {
    const refreshed = await fetchRefreshToken();
    token = refreshed.access_token;
  }

  const searchParams = new URLSearchParams(queryParams);
  const queryString = searchParams.toString();
  const url = `${BASE_URL}${endpoint}${queryString ? `?${queryString}` : ""}`;

  const doRequest = (t: string) =>
    fetch(url, { headers: { Authorization: `Bearer ${t}` } });

  let response = await doRequest(token);

  if (response.status === 401) {
    token = await tryRefreshOrRedirect();
    response = await doRequest(token);
  }

  if (response.status === 401) {
    clearSession();
    redirectToLogin();
    throw new Error("Sesión expirada");
  }

  if (!response.ok) {
    throw new Error(`Error ${response.status}: ${response.statusText}`);
  }

  return response.blob();
}

// ── Helper concreto para logs con query params ─────────────

export async function fetchLogsRequest(
  params: FetchLogsParams = {}
): Promise<LogsSearchResponse> {
  const searchParams = new URLSearchParams();

  if (params.page !== undefined) searchParams.set("page", String(params.page));
  if (params.limit !== undefined) searchParams.set("limit", String(params.limit));
  if (params.q) searchParams.set("q", params.q);
  if (params.severity !== undefined) searchParams.set("severity", String(params.severity));
  if (params.start_date) searchParams.set("start_date", params.start_date);
  if (params.end_date) searchParams.set("end_date", params.end_date);
  if (params.last_days !== undefined) searchParams.set("last_days", String(params.last_days));
  if (params.search_field) {
    searchParams.set("search_field", params.search_field);
  }

  if (params.search_value) {
    searchParams.set("search_value", params.search_value);
  }

  if (params.time_range) {
    searchParams.set("time_range", params.time_range);
  }

  const queryString = searchParams.toString();
  const endpoint = queryString ? `/api/v1/logs?${queryString}` : `/api/v1/logs`;

  return fetchFromApi<LogsSearchResponse>(endpoint);
}