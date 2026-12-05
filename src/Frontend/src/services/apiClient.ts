import {
  AuditLogEntry,
  ClientSummary,
  ComplianceSummary,
  PortfolioValuation,
  SimulationSummary,
} from "../types/api";

const RAW_BASE = import.meta.env.VITE_API_BASE_URL || "";
export const API_BASE_URL = RAW_BASE.trim().replace(/\/+$/, "");

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  if (!API_BASE_URL) {
    throw new Error(
      "VITE_API_BASE_URL is not set on this deployment. Add your Render backend URL in Vercel Environment Variables and redeploy."
    );
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      headers: {
        "Content-Type": "application/json",
        ...(init?.headers || {}),
      },
      ...init,
    });
  } catch (err) {
    const detail = err instanceof Error ? err.message : "Network error";
    throw new Error(
      `Unable to reach backend (${API_BASE_URL}${path}): ${detail}. Check that Render is awake and CORS_ORIGINS allows this Vercel domain.`
    );
  }

  if (!response.ok) {
    const body = await response.text().catch(() => "");
    throw new Error(`Backend ${response.status} on ${path}: ${body || response.statusText}`);
  }

  return (await response.json()) as T;
}

export const apiClient = {
  getClients: () => request<ClientSummary[]>("/clients"),
  getPortfolio: (clientId: string) =>
    request<PortfolioValuation>(`/portfolios/${encodeURIComponent(clientId)}`),
  getComplianceSummary: () => request<ComplianceSummary>("/compliance/summary"),
  getClientAudit: (clientId: string) =>
    request<AuditLogEntry[]>(`/audit/${encodeURIComponent(clientId)}`),
  startSimulation: (maxSteps?: number) =>
    request<SimulationSummary>("/simulation/start", {
      method: "POST",
      body: JSON.stringify(maxSteps ? { max_steps: maxSteps } : {}),
    }),
  pauseSimulation: (_simulationId?: string) =>
    request<{ simulation_id: string; status: string }>("/simulation/pause", {
      method: "POST",
    }),
};