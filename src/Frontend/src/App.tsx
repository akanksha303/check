import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  ShieldCheck,
  Users,
  Play,
  Pause,
  RotateCcw,
  Layers,
  Lock,
  ArrowRight,
  RefreshCw,
} from "lucide-react";
import { apiClient, API_BASE_URL } from "./services/apiClient";
import {
  AuditLogEntry,
  ClientSummary,
  ComplianceSummary,
  PortfolioValuation,
  SimulationSummary,
} from "./types/api";
import { AllocationChart } from "./components/AllocationChart";

type TabKey = "overview" | "clients" | "simulation" | "compliance";

function toNum(value: string | number | null | undefined, fallback = 0): number {
  if (value === null || value === undefined || value === "") return fallback;
  const parsed = typeof value === "number" ? value : Number(value);
  return Number.isFinite(parsed) ? parsed : fallback;
}

const ORCHESTRATION_STAGES = [
  {
    step: "01",
    title: "Market Snapshot",
    detail: "Point-in-time OHLCV & risk state",
    tone: "bg-iris/70 border-indigo-200/70",
  },
  {
    step: "02",
    title: "50 Mandate Agents",
    detail: "Autonomous allocation & drift logic",
    tone: "bg-blush border-coral/25",
  },
  {
    step: "03",
    title: "Compliance Gate",
    detail: "Pre-trade mandate & cash invariants",
    tone: "bg-mist border-slate-200",
  },
  {
    step: "04",
    title: "Execution & Audit",
    detail: "Deterministic settlement & hash chain",
    tone: "bg-iris/70 border-indigo-200/70",
  },
];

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

  const refreshAll = useCallback(async (targetClientId: string) => {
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
  }, []);

  useEffect(() => {
    let cancelled = false;
    refreshAll(selectedClientId).catch((err: unknown) => {
      if (!cancelled) {
        setError(err instanceof Error ? err.message : "Failed to load application state");
      }
    });
    return () => {
      cancelled = true;
    };
  }, [selectedClientId, refreshAll]);

  async function handleRunBatch(maxSteps?: number) {
    try {
      setBusy(true);
      setError(null);
      const summary = await apiClient.startSimulation(maxSteps);
      setSimSummary(summary);
      await refreshAll(selectedClientId);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Simulation run failed");
    } finally {
      setBusy(false);
    }
  }

  async function handlePauseSimulation() {
    if (!simSummary) return;
    try {
      setBusy(true);
      setError(null);
      await apiClient.pauseSimulation(simSummary.simulation_id);
      await refreshAll(selectedClientId);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to pause simulation");
    } finally {
      setBusy(false);
    }
  }

  const isConnected = !error && (clients.length > 0 || valuation !== null || compliance !== null);

  return (
    <div className="min-h-screen bg-white text-ink flex flex-col">
      {/* Top Enterprise Header */}
      <header className="sticky top-0 z-20 bg-white/95 backdrop-blur border-b border-slate-200/80">
        <div className="max-w-[1440px] mx-auto px-6 h-16 flex items-center justify-between gap-4">
          <div className="flex items-center gap-8">
            <div className="flex items-center gap-2.5">
              <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-ink text-white font-bold text-sm">
                M
              </span>
              <div className="leading-tight">
                <span className="font-extrabold tracking-tight text-base text-ink">Mandate</span>
                <span className="font-extrabold tracking-tight text-base text-coral ml-0.5">OS</span>
                <span className="hidden sm:inline-block ml-2 text-[11px] font-medium px-2 py-0.5 rounded-full bg-mist text-muted">
                  Problem 05
                </span>
              </div>
            </div>

            <nav className="hidden md:flex items-center gap-1">
              {[
                { id: "overview", label: "Overview", icon: Activity },
                { id: "clients", label: "50 Mandates", icon: Users },
                { id: "simulation", label: "Orchestration", icon: Layers },
                { id: "compliance", label: "Compliance & Audit", icon: ShieldCheck },
              ].map((item) => {
                const Icon = item.icon;
                const active = activeTab === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setActiveTab(item.id as TabKey)}
                    className={`inline-flex items-center gap-2 px-3.5 py-2 rounded-lg text-sm font-medium transition ${
                      active
                        ? "bg-blush text-coral font-semibold"
                        : "text-muted hover:text-ink hover:bg-mist"
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                    {item.label}
                  </button>
                );
              })}
            </nav>
          </div>

          <div className="flex items-center gap-2.5">
            <span
              className={`hidden sm:inline-flex items-center gap-1.5 text-xs font-mono px-2.5 py-1 rounded-full border ${
                isConnected
                  ? "bg-emerald-50 text-emerald-800 border-emerald-200"
                  : "bg-amber-50 text-amber-800 border-amber-200"
              }`}
              title={API_BASE_URL || "VITE_API_BASE_URL not configured"}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  isConnected ? "bg-emerald-500" : "bg-amber-500"
                }`}
              />
              {isConnected ? "Engine Online" : "Awaiting Engine"}
            </span>

            <button
              type="button"
              disabled={busy}
              onClick={() => handleRunBatch(30)}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-sm font-semibold bg-coral text-white hover:bg-coralDark disabled:opacity-50 transition shadow-sm"
            >
              <Play className="w-3.5 h-3.5" /> Step 30 Days
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => handleRunBatch()}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg text-sm font-semibold bg-ink text-white hover:bg-slate-800 disabled:opacity-50 transition"
            >
              <RotateCcw className="w-3.5 h-3.5" /> Run 504d Horizon
            </button>
            {simSummary && (
              <button
                type="button"
                disabled={busy}
                onClick={handlePauseSimulation}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium border border-slate-300 text-ink hover:bg-mist disabled:opacity-50 transition"
              >
                <Pause className="w-3.5 h-3.5" /> Pause
              </button>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-[1440px] w-full mx-auto px-6 py-7 space-y-7">
        {/* Editorial Hero Banner */}
        <section className="relative overflow-hidden rounded-3xl border border-slate-200/80 bg-gradient-to-br from-blush via-white to-iris/60 p-7 lg:p-9">
          <div className="relative z-10 flex flex-col lg:flex-row lg:items-end justify-between gap-6">
            <div className="max-w-2xl space-y-2.5">
              <p className="text-xs font-bold uppercase tracking-[0.16em] text-coral">
                Autonomous Multi-Agent Portfolio Orchestration
              </p>
              <h1 className="text-3xl sm:text-4xl font-extrabold tracking-tight text-ink leading-[1.15]">
                Built for Mandates.{" "}
                <span className="text-coral">Designed for Zero-Breach Trust.</span>
              </h1>
              <p className="text-sm sm:text-base text-muted max-w-xl">
                Continuous asset allocation across 50 distinct client mandates over a 504-trading-day
                horizon with deterministic pre-trade compliance and verifiable audit trails.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-3 bg-white/90 backdrop-blur border border-slate-200/90 rounded-2xl p-3.5 shadow-sm">
              <div>
                <label
                  htmlFor="client-select"
                  className="block text-[11px] font-semibold uppercase tracking-wider text-muted"
                >
                  Inspect Account
                </label>
                <select
                  id="client-select"
                  value={selectedClientId}
                  onChange={(e) => setSelectedClientId(e.target.value)}
                  className="mt-0.5 font-mono text-sm font-semibold text-ink bg-transparent focus:outline-none cursor-pointer pr-2"
                >
                  {clients.length === 0 ? (
                    <option value={selectedClientId}>{selectedClientId}</option>
                  ) : (
                    clients.map((c) => (
                      <option key={c.client_id} value={c.client_id}>
                        {c.client_id} · {c.risk_profile.toUpperCase()}
                      </option>
                    ))
                  )}
                </select>
              </div>
              <button
                type="button"
                disabled={busy}
                onClick={() => refreshAll(selectedClientId).catch((e: unknown) => {
                  setError(e instanceof Error ? e.message : "Refresh failed");
                })}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold bg-mist hover:bg-slate-200/70 text-ink transition"
                title="Refresh live state"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${busy ? "animate-spin" : ""}`} /> Sync
              </button>
            </div>
          </div>

          {/* 4-Stage Orchestration Strip */}
          <div className="relative z-10 mt-7 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
            {ORCHESTRATION_STAGES.map((stage, idx) => (
              <div
                key={stage.step}
                className={`rounded-2xl border p-4 ${stage.tone} transition`}
              >
                <div className="flex items-center justify-between text-xs font-mono font-bold text-ink/70">
                  <span>{stage.step}</span>
                  {idx < ORCHESTRATION_STAGES.length - 1 && (
                    <ArrowRight className="w-3.5 h-3.5 text-muted hidden lg:block" />
                  )}
                </div>
                <div className="mt-1.5 font-bold text-sm text-ink">{stage.title}</div>
                <div className="mt-0.5 text-xs text-muted">{stage.detail}</div>
              </div>
            ))}
          </div>
        </section>

        {/* Connection / Error Alert */}
        {error && (
          <div className="rounded-2xl border border-red-200 bg-red-50/90 p-4 text-sm text-red-900 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="space-y-1">
              <p className="font-semibold">Connection Diagnostic</p>
              <p className="font-mono text-xs break-all">{error}</p>
            </div>
            <button
              type="button"
              onClick={() => refreshAll(selectedClientId).catch((e: unknown) => {
                setError(e instanceof Error ? e.message : "Retry failed");
              })}
              className="shrink-0 px-3.5 py-2 rounded-lg bg-red-900 text-white text-xs font-semibold hover:bg-red-800 transition"
            >
              Retry Connection
            </button>
          </div>
        )}

        {/* Primary Metric Cards */}
        <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="rounded-2xl border border-slate-200/90 bg-white p-5 shadow-sm">
            <p className="text-xs font-semibold uppercase tracking-wider text-muted">
              Client Total NAV
            </p>
            <p className="mt-2 text-2xl sm:text-3xl font-extrabold font-mono text-ink">
              ${valuation ? toNum(valuation.total_nav).toLocaleString() : "—"}
            </p>
            <p className="mt-1.5 text-xs text-muted font-mono">Account: {selectedClientId}</p>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-blush/60 p-5 shadow-sm">
            <p className="text-xs font-semibold uppercase tracking-wider text-coral">
              Cumulative Return
            </p>
            <p className="mt-2 text-2xl sm:text-3xl font-extrabold font-mono text-ink">
              {valuation ? `${(toNum(valuation.cumulative_return) * 100).toFixed(2)}%` : "—"}
            </p>
            <p className="mt-1.5 text-xs text-muted">504-day simulated trajectory</p>
          </div>

          <div className="rounded-2xl border border-slate-200/90 bg-white p-5 shadow-sm">
            <p className="text-xs font-semibold uppercase tracking-wider text-muted">
              Executed / Rejected Orders
            </p>
            <p className="mt-2 text-2xl sm:text-3xl font-extrabold font-mono text-ink">
              {compliance
                ? `${toNum(compliance.total_orders_executed)} / ${toNum(compliance.total_orders_rejected)}`
                : "0 / 0"}
            </p>
            <p className="mt-1.5 text-xs text-muted">Pre-trade mandate enforcement</p>
          </div>

          <div className="rounded-2xl border border-emerald-200/80 bg-emerald-50/40 p-5 shadow-sm">
            <p className="text-xs font-semibold uppercase tracking-wider text-emerald-800">
              Executed Compliance Violations
            </p>
            <p className="mt-2 text-2xl sm:text-3xl font-extrabold font-mono text-emerald-900">
              {compliance ? toNum(compliance.executed_compliance_violations) : 0}
            </p>
            <p className="mt-1.5 text-xs text-emerald-800/80 inline-flex items-center gap-1">
              <Lock className="w-3 h-3" /> Hard invariant guarantee
            </p>
          </div>
        </section>

        {/* Mobile Tab Switcher */}
        <div className="flex md:hidden gap-1.5 overflow-x-auto pb-1">
          {[
            { id: "overview", label: "Overview" },
            { id: "clients", label: "50 Mandates" },
            { id: "simulation", label: "Orchestration" },
            { id: "compliance", label: "Compliance & Audit" },
          ].map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setActiveTab(t.id as TabKey)}
              className={`px-3.5 py-2 rounded-lg text-xs font-semibold whitespace-nowrap ${
                activeTab === t.id ? "bg-coral text-white" : "bg-mist text-muted"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        {/* Simulation Summary Card */}
        {activeTab === "simulation" && (
          <section className="rounded-2xl border border-slate-200/90 bg-white p-6 space-y-3 shadow-sm">
            <div className="flex items-center justify-between">
              <div>
                <span className="text-xs font-mono font-bold text-coral">03 · RUN TELEMETRY</span>
                <h2 className="text-lg font-bold text-ink">Latest Orchestration Batch</h2>
              </div>
            </div>
            {simSummary ? (
              <pre className="text-xs font-mono bg-mist border border-slate-200/80 text-ink rounded-xl p-4 overflow-x-auto">
                {JSON.stringify(simSummary, null, 2)}
              </pre>
            ) : (
              <p className="text-sm text-muted">
                No simulation batch run yet in this session. Click &ldquo;Step 30 Days&rdquo; or
                &ldquo;Run 504d Horizon&rdquo; above to execute across all 50 mandates.
              </p>
            )}
          </section>
        )}

        {/* Portfolio Allocation Card */}
        {(activeTab === "overview" || activeTab === "simulation") && valuation && (
          <section className="relative overflow-hidden rounded-2xl border border-slate-200/90 bg-white p-6 space-y-4 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <span className="text-xs font-mono font-bold text-coral">01 · PORTFOLIO STATE</span>
                <h2 className="text-lg font-bold text-ink">
                  Allocation Breakdown ({valuation.as_of_date})
                </h2>
              </div>
              <span className="text-xs font-mono bg-mist border border-slate-200/80 px-3.5 py-1.5 rounded-full text-ink font-medium">
                Cash: {(toNum(valuation.cash_weight) * 100).toFixed(2)}% · Equity:{" "}
                {(toNum(valuation.equity_weight) * 100).toFixed(2)}%
              </span>
            </div>
            <AllocationChart allocations={valuation.allocations} />
          </section>
        )}

        {/* 50 Client Mandates Table */}
        {activeTab === "clients" && (
          <section className="rounded-2xl border border-slate-200/90 bg-white overflow-hidden shadow-sm">
            <div className="px-6 py-4 border-b border-slate-200/80 flex items-center justify-between">
              <div>
                <span className="text-xs font-mono font-bold text-coral">02 · MANDATE REGISTRY</span>
                <h2 className="text-lg font-bold text-ink">Client Accounts ({clients.length})</h2>
              </div>
              <span className="text-xs text-muted">Click any row to inspect portfolio valuation</span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="bg-mist text-muted text-xs uppercase tracking-wider">
                  <tr>
                    <th className="px-5 py-3.5">Client</th>
                    <th className="px-5 py-3.5">Risk Profile</th>
                    <th className="px-5 py-3.5">Cash Balance</th>
                    <th className="px-5 py-3.5">Max Equity</th>
                    <th className="px-5 py-3.5">Min Cash</th>
                    <th className="px-5 py-3.5">Restricted Tickers</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200/80">
                  {clients.map((c) => (
                    <tr
                      key={c.client_id}
                      onClick={() => {
                        setSelectedClientId(c.client_id);
                        setActiveTab("overview");
                      }}
                      className="hover:bg-blush/50 cursor-pointer transition"
                    >
                      <td className="px-5 py-3 font-mono font-semibold text-ink">{c.client_id}</td>
                      <td className="px-5 py-3 capitalize text-muted">{c.risk_profile}</td>
                      <td className="px-5 py-3 font-mono text-ink">
                        ${toNum(c.cash_balance).toLocaleString()}
                      </td>
                      <td className="px-5 py-3 font-mono text-ink">
                        {(toNum(c.max_equity_weight) * 100).toFixed(0)}%
                      </td>
                      <td className="px-5 py-3 font-mono text-ink">
                        {(toNum(c.min_cash_weight) * 100).toFixed(0)}%
                      </td>
                      <td className="px-5 py-3 font-mono text-xs text-coral font-medium">
                        {c.restricted_tickers.join(", ") || "None"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {/* Compliance & Audit Trail */}
        {activeTab === "compliance" && (
          <section className="rounded-2xl border border-slate-200/90 bg-white p-6 space-y-4 shadow-sm">
            <div>
              <span className="text-xs font-mono font-bold text-coral">04 · AUDIT LEDGER</span>
              <h2 className="text-lg font-bold text-ink">
                Immutable Audit Trail — {selectedClientId}
              </h2>
            </div>
            <div className="divide-y divide-slate-200/80 text-sm">
              {auditLogs.length === 0 ? (
                <p className="text-muted py-4">
                  No audit events recorded yet for {selectedClientId}.
                </p>
              ) : (
                auditLogs.map((log) => (
                  <div key={log.audit_id} className="py-3 flex items-start justify-between gap-4">
                    <div>
                      <span className="font-mono text-xs font-semibold px-2.5 py-1 rounded-md bg-mist text-ink mr-2.5">
                        {log.event_type}
                      </span>
                      <span className="text-ink">{log.reason}</span>
                    </div>
                    <span className="text-xs font-mono text-muted shrink-0">{log.actor}</span>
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