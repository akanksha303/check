import { useEffect, useState } from "react";
import { Activity, ShieldCheck, Users, Play, Pause, RotateCcw } from "lucide-react";
import { apiClient } from "./services/apiClient";
import {
  AuditLogEntry,
  ClientSummary,
  ComplianceSummary,
  PortfolioValuation,
  SimulationSummary,
} from "./types/api";
import { AllocationChart } from "./components/AllocationChart";

type TabKey = "overview" | "clients" | "simulation" | "compliance";

export function App() {
  const [activeTab, setActiveTab] = useState<TabKey>("overview");
  const [clients, setClients] = useState<ClientSummary[]>([]);
  const [selectedClientId, setSelectedClientId] = useState<string>("CLIENT-001");
  const [valuation, setValuation] = useState<PortfolioValuation | null>(null);
  const [compliance, setCompliance] = useState<ComplianceSummary | null>(null);
  const [auditLogs, setAuditLogs] = useState<AuditLogEntry[]>([]);
  const [simSummary, setSimSummary] = useState<SimulationSummary | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function refreshAll(targetClientId = selectedClientId) {
    try {
      setError(null);
      const [clientList, comp, val, logs] = await Promise.all([
        apiClient.getClients(),
        apiClient.getComplianceSummary(),
        apiClient.getPortfolio(targetClientId),
        apiClient.getClientAudit(targetClientId),
      ]);
      setClients(clientList);
      setCompliance(comp);
      setValuation(val);
      setAuditLogs(logs);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load application state");
    }
  }

  useEffect(() => {
    refreshAll(selectedClientId);
  }, [selectedClientId]);

  async function handleRunBatch(maxSteps?: number) {
    try {
      setBusy(true);
      setError(null);
      const summary = await apiClient.startSimulation(maxSteps);
      setSimSummary(summary);
      await refreshAll(selectedClientId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Simulation run failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex">
      <aside className="w-64 bg-indigo-950 text-slate-100 p-5 flex flex-col justify-between">
        <div className="space-y-6">
          <div>
            <p className="text-xs uppercase tracking-widest text-teal-300">Autonomous Mandate OS</p>
            <h1 className="text-lg font-semibold mt-1">Portfolio & Compliance</h1>
          </div>

          <nav className="space-y-1 text-sm">
            <button
              onClick={() => setActiveTab("overview")}
              className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-left ${
                activeTab === "overview" ? "bg-indigo-800 text-white" : "text-slate-300 hover:bg-indigo-900"
              }`}
            >
              <Activity className="w-4 h-4" /> Overview & Valuation
            </button>
            <button
              onClick={() => setActiveTab("clients")}
              className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-left ${
                activeTab === "clients" ? "bg-indigo-800 text-white" : "text-slate-300 hover:bg-indigo-900"
              }`}
            >
              <Users className="w-4 h-4" /> 50 Client Mandates
            </button>
            <button
              onClick={() => setActiveTab("simulation")}
              className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-left ${
                activeTab === "simulation" ? "bg-indigo-800 text-white" : "text-slate-300 hover:bg-indigo-900"
              }`}
            >
              <Play className="w-4 h-4" /> Simulation Engine
            </button>
            <button
              onClick={() => setActiveTab("compliance")}
              className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-left ${
                activeTab === "compliance" ? "bg-indigo-800 text-white" : "text-slate-300 hover:bg-indigo-900"
              }`}
            >
              <ShieldCheck className="w-4 h-4" /> Compliance & Audit
            </button>
          </nav>
        </div>

        <div className="text-xs text-slate-400 border-t border-indigo-800 pt-3">
          Active Client: <span className="text-teal-300 font-mono">{selectedClientId}</span>
        </div>
      </aside>

      <main className="flex-1 p-7 space-y-6 overflow-y-auto">
        <header className="flex flex-wrap items-center justify-between gap-4 bg-white border border-slate-200 rounded-xl p-4">
          <div className="flex items-center gap-3">
            <label className="text-sm font-medium text-slate-600">Inspect Account:</label>
            <select
              value={selectedClientId}
              onChange={(e) => setSelectedClientId(e.target.value)}
              className="border border-slate-300 rounded-lg px-3 py-1.5 text-sm font-mono bg-white"
            >
              {clients.map((c) => (
                <option key={c.client_id} value={c.client_id}>
                  {c.client_id} — {c.risk_profile.toUpperCase()}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-2">
            <button
              disabled={busy}
              onClick={() => handleRunBatch(30)}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-sm font-medium bg-teal-700 text-white hover:bg-teal-800 disabled:opacity-50"
            >
              <Play className="w-4 h-4" /> Step 30 Days
            </button>
            <button
              disabled={busy}
              onClick={() => handleRunBatch()}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-sm font-medium bg-indigo-900 text-white hover:bg-indigo-950 disabled:opacity-50"
            >
              <RotateCcw className="w-4 h-4" /> Run Full Horizon
            </button>
            {simSummary && (
              <button
                disabled={busy}
                onClick={async () => {
                  await apiClient.pauseSimulation(simSummary.simulation_id);
                  await refreshAll(selectedClientId);
                }}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium border border-slate-300 hover:bg-slate-100"
              >
                <Pause className="w-4 h-4" /> Pause
              </button>
            )}
          </div>
        </header>

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-800 px-4 py-3 rounded-xl text-sm">
            {error}
          </div>
        )}

        <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-white border border-slate-200 rounded-xl p-4">
            <p className="text-xs text-slate-500">Client Total NAV</p>
            <p className="text-2xl font-semibold mt-1 font-mono">
              ${valuation ? Number(valuation.total_nav).toLocaleString() : "—"}
            </p>
          </div>
          <div className="bg-white border border-slate-200 rounded-xl p-4">
            <p className="text-xs text-slate-500">Cumulative Return</p>
            <p className="text-2xl font-semibold mt-1 font-mono text-teal-700">
              {valuation ? `${(parseFloat(valuation.cumulative_return) * 100).toFixed(2)}%` : "—"}
            </p>
          </div>
          <div className="bg-white border border-slate-200 rounded-xl p-4">
            <p className="text-xs text-slate-500">Executed / Rejected Orders</p>
            <p className="text-2xl font-semibold mt-1 font-mono">
              {compliance ? `${compliance.total_orders_executed} / ${compliance.total_orders_rejected}` : "0 / 0"}
            </p>
          </div>
          <div className="bg-white border border-slate-200 rounded-xl p-4">
            <p className="text-xs text-slate-500">Executed Compliance Violations</p>
            <p className="text-2xl font-semibold mt-1 font-mono text-indigo-900">
              {compliance ? compliance.executed_compliance_violations : 0}
            </p>
          </div>
        </section>

        {(activeTab === "overview" || activeTab === "simulation") && valuation && (
          <section className="bg-white border border-slate-200 rounded-xl p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold">
                Allocation Breakdown ({valuation.as_of_date})
              </h2>
              <span className="text-xs font-mono text-slate-500">
                Cash: {(parseFloat(valuation.cash_weight) * 100).toFixed(2)}% | Equity:{" "}
                {(parseFloat(valuation.equity_weight) * 100).toFixed(2)}%
              </span>
            </div>
            <AllocationChart allocations={valuation.allocations} />
          </section>
        )}

        {activeTab === "clients" && (
          <section className="bg-white border border-slate-200 rounded-xl overflow-hidden">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-100 text-slate-600 text-xs uppercase">
                <tr>
                  <th className="px-4 py-3">Client</th>
                  <th className="px-4 py-3">Profile</th>
                  <th className="px-4 py-3">Cash Balance</th>
                  <th className="px-4 py-3">Max Equity</th>
                  <th className="px-4 py-3">Min Cash</th>
                  <th className="px-4 py-3">Restricted</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {clients.map((c) => (
                  <tr
                    key={c.client_id}
                    onClick={() => {
                      setSelectedClientId(c.client_id);
                      setActiveTab("overview");
                    }}
                    className="hover:bg-slate-50 cursor-pointer"
                  >
                    <td className="px-4 py-2.5 font-mono font-medium">{c.client_id}</td>
                    <td className="px-4 py-2.5 capitalize">{c.risk_profile}</td>
                    <td className="px-4 py-2.5 font-mono">${Number(c.cash_balance).toLocaleString()}</td>
                    <td className="px-4 py-2.5 font-mono">{(parseFloat(c.max_equity_weight) * 100).toFixed(0)}%</td>
                    <td className="px-4 py-2.5 font-mono">{(parseFloat(c.min_cash_weight) * 100).toFixed(0)}%</td>
                    <td className="px-4 py-2.5 font-mono text-xs text-amber-800">
                      {c.restricted_tickers.join(", ") || "None"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        )}

        {activeTab === "compliance" && (
          <section className="bg-white border border-slate-200 rounded-xl p-5 space-y-3">
            <h2 className="text-base font-semibold">Audit Trail — {selectedClientId}</h2>
            <div className="divide-y divide-slate-200 text-sm">
              {auditLogs.length === 0 ? (
                <p className="text-slate-500 py-4">No audit events recorded yet for {selectedClientId}.</p>
              ) : (
                auditLogs.map((log) => (
                  <div key={log.audit_id} className="py-2.5 flex items-start justify-between gap-4">
                    <div>
                      <span className="font-mono text-xs px-2 py-0.5 rounded bg-slate-100 mr-2">
                        {log.event_type}
                      </span>
                      <span className="text-slate-800">{log.reason}</span>
                    </div>
                    <span className="text-xs font-mono text-slate-400 shrink-0">{log.actor}</span>
                  </div>
                ))
              )}
            </div>
          </section>
        )}
      </main>
    </div>
  );
}

export default App;