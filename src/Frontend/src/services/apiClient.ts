import {
  AuditLogEntry,
  ClientCreatePayload,
  ClientSummary,
  ComplianceSummary,
  ExecutionOutcome,
  FleetPortfolioSummary,
  MarketLatestResponse,
  PortfolioDetailResponse,
  PortfolioValuation,
  SimulationSummary,
  StressTestResponse,
} from "../types/api";

const STORAGE_KEY = "yubi_api_base_url";
const ENV_BASE = (import.meta.env.VITE_API_BASE_URL || "").trim().replace(/\/+$/, "");

function normalizeUrl(url: string): string {
  return url.trim().replace(/\/+$/, "");
}

export function getApiBaseUrl(): string {
  if (typeof window !== "undefined") {
    const override = window.localStorage.getItem(STORAGE_KEY);
    if (override && override.trim()) {
      return normalizeUrl(override);
    }
  }
  if (ENV_BASE) {
    return ENV_BASE;
  }
  if (
    typeof window !== "undefined" &&
    (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1")
  ) {
    return "/api";
  }
  return "";
}

export function setCustomApiBaseUrl(url: string): void {
  if (typeof window === "undefined") return;
  const cleaned = normalizeUrl(url);
  if (cleaned) {
    window.localStorage.setItem(STORAGE_KEY, cleaned);
  } else {
    window.localStorage.removeItem(STORAGE_KEY);
  }
}

export const API_BASE_URL = ENV_BASE;

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const baseUrl = getApiBaseUrl();
  if (!baseUrl) {
    throw new Error(
      "Backend API URL is not configured. Set VITE_API_BASE_URL in Vercel or click 'Configure API' in the top bar to connect your Render backend URL."
    );
  }

  let response: Response;
  try {
    response = await fetch(`${baseUrl}${path}`, {
      headers: {
        "Content-Type": "application/json",
        ...(init?.headers || {}),
      },
      ...init,
    });
  } catch (err) {
    const detail = err instanceof Error ? err.message : "Network error";
    throw new Error(
      `Unable to reach backend (${baseUrl}${path}): ${detail}. Ensure Render is awake and CORS allows this origin.`
    );
  }

  if (!response.ok) {
    const body = await response.text().catch(() => "");
    let parsedDetail = body;
    try {
      const json = JSON.parse(body) as { detail?: string };
      if (json && json.detail) {
        parsedDetail = typeof json.detail === "string" ? json.detail : JSON.stringify(json.detail);
      }
    } catch {
      // keep raw text
    }
    throw new Error(`Backend ${response.status} on ${path}: ${parsedDetail || response.statusText}`);
  }

  return (await response.json()) as T;
}

export const apiClient = {
  getHealth: () => request<{ status: string }>("/health"),
  getClients: () => request<ClientSummary[]>("/clients"),
  createClient: (payload: ClientCreatePayload) =>
    request<ClientSummary>("/clients", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getFleetPortfolios: () => request<FleetPortfolioSummary[]>("/portfolios"),
  getPortfolio: (clientId: string) =>
    request<PortfolioValuation>(`/portfolios/${encodeURIComponent(clientId)}`),
  getPortfolioDetail: (clientId: string) =>
    request<PortfolioDetailResponse>(`/portfolios/${encodeURIComponent(clientId)}/detail`),
  getComplianceSummary: () => request<ComplianceSummary>("/compliance/summary"),
  getClientAudit: (clientId: string) =>
    request<AuditLogEntry[]>(`/audit/${encodeURIComponent(clientId)}`),
  getAllAudit: (params?: { client_id?: string; event_type?: string; limit?: number }) => {
    const search = new URLSearchParams();
    if (params?.client_id) search.set("client_id", params.client_id);
    if (params?.event_type) search.set("event_type", params.event_type);
    if (params?.limit) search.set("limit", String(params.limit));
    const qs = search.toString();
    return request<AuditLogEntry[]>(`/audit${qs ? `?${qs}` : ""}`);
  },
  getCurrentSimulation: () => request<SimulationSummary>("/simulation/current"),
  startSimulation: (maxSteps?: number) =>
    request<SimulationSummary>("/simulation/start", {
      method: "POST",
      body: JSON.stringify(maxSteps ? { max_steps: maxSteps } : {}),
    }),
  pauseSimulation: () =>
    request<{ simulation_id: string; status: string }>("/simulation/pause", {
      method: "POST",
    }),
  resumeSimulation: () =>
    request<{ simulation_id: string; status: string }>("/simulation/resume", {
      method: "POST",
    }),
  resetSimulation: (opts?: { seed?: number; client_count?: number; trading_days?: number }) =>
    request<SimulationSummary>("/simulation/reset", {
      method: "POST",
      body: JSON.stringify(opts || {}),
    }),
  getLatestMarket: () => request<MarketLatestResponse>("/simulation/market/latest"),
  submitTestOrder: (payload: {
    client_id: string;
    ticker: string;
    side: "BUY" | "SELL";
    quantity: string;
    idempotency_key?: string;
  }) =>
    request<ExecutionOutcome>("/simulation/test-order", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  runStressTest: (payload: { shock_pct: number; steps: number }) =>
    request<StressTestResponse>("/simulation/stress-test", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getAuditExportUrl: (params: {
    format: "csv" | "json";
    client_id?: string;
    event_type?: string;
  }) => {
    const base = getApiBaseUrl();
    const search = new URLSearchParams({ format: params.format });
    if (params.client_id) search.set("client_id", params.client_id);
    if (params.event_type && params.event_type !== "ALL") search.set("event_type", params.event_type);
    return `${base}/audit/export?${search.toString()}`;
  },
};
