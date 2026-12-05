import {
  AuditLogEntry,
  ClientSummary,
  ComplianceSummary,
  PortfolioValuation,
  SimulationSummary,
} from "../types/api";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    ...init,
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status} on ${path}: ${body}`);
  }
  return res.json() as Promise<T>;
}

export const apiClient = {
  health: () => request<{ status: string }>("/health"),
  getClients: () => request<ClientSummary[]>("/clients"),
  getPortfolio: (clientId: string) => request<PortfolioValuation>(`/portfolios/${clientId}`),
  startSimulation: (maxSteps?: number) =>
    request<SimulationSummary>("/simulation/start", {
      method: "POST",
      body: JSON.stringify(maxSteps ? { max_steps: maxSteps } : {}),
    }),
  pauseSimulation: (simulationId: string) =>
    request<{ simulation_id: string; status: string }>("/simulation/pause", {
      method: "POST",
      body: JSON.stringify({ simulation_id: simulationId }),
    }),
  resumeSimulation: (simulationId: string) =>
    request<{ simulation_id: string; status: string }>("/simulation/resume", {
      method: "POST",
      body: JSON.stringify({ simulation_id: simulationId }),
    }),
  getSimulationStatus: (simulationId: string) =>
    request<SimulationSummary>(`/simulation/${simulationId}/status`),
  getComplianceSummary: () => request<ComplianceSummary>("/compliance/summary"),
  getClientAudit: (clientId: string) => request<AuditLogEntry[]>(`/audit/${clientId}`),
};