import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  ShieldCheck,
  Users,
  Play,
  Pause,
  RotateCcw,
  Layers,
  ArrowRight,
  RefreshCw,
  Settings2,
} from "lucide-react";
import { apiClient, getApiBaseUrl } from "./services/apiClient";
import {
  AuditLogEntry,
  ClientCreatePayload,
  ClientSummary,
  ComplianceSummary,
  ExecutionOutcome,
  FleetPortfolioSummary,
  MarketLatestResponse,
  PortfolioDetailResponse,
  SimulationSummary,
  StressTestResponse,
} from "./types/api";
import { OverviewView } from "./views/OverviewView";
import { ClientsAndPolicyView } from "./views/ClientsAndPolicyView";
import { SimulationControlView } from "./views/SimulationControlView";
import { ComplianceAuditView } from "./views/ComplianceAuditView";
import { EngineConnectionModal } from "./components/EngineConnectionModal";

type TabKey = "overview" | "clients" | "simulation" | "compliance";

const ORCHESTRATION_STAGES = [
  {
    step: "01",
    title: "Market Snapshot",
    detail: "Point-in-time OHLCV & SMA/volatility",
    tone: "bg-iris/70 border-indigo-200/70",
  },
  {
    step: "02",
    title: "50 Mandate Agents",
    detail: "LangGraph regime & drift proposals",
    tone: "bg-blush border-coral/25",
  },
  {
    step: "03",
    title: "Compliance Gate",
    detail: "Zero-LLM deterministic policy checks",
    tone: "bg-mist border-slate-200",
  },
  {
    step: "04",
    title: "Execution & Audit",
    detail: "Idempotent Decimal ledger & log trail",
    tone: "bg-iris/70 border-indigo-200/70",
  },
];

export function App() {
  const [activeTab, setActiveTab] = useState<TabKey>("overview");
  const [clients, setClients] = useState<ClientSummary[]>([]);
  const [fleet, setFleet] = useState<FleetPortfolioSummary[]>([]);
  const [selectedClientId, setSelectedClientId] = useState<string>("CLIENT-001");
  const [detail, setDetail] = useState<PortfolioDetailResponse | null>(null);
  const [compliance, setCompliance] = useState<ComplianceSummary | null>(null);
  const [auditLogs, setAuditLogs] = useState<AuditLogEntry[]>([]);
  const [globalAuditLogs, setGlobalAuditLogs] = useState<AuditLogEntry[]>([]);
  const [simSummary, setSimSummary] = useState<SimulationSummary | null>(null);
  const [market, setMarket] = useState<MarketLatestResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [apiModalOpen, setApiModalOpen] = useState(false);

  const refreshAll = useCallback(async (targetClientId: string) => {
    setError(null);
    const [clientList, fleetList, comp, clientDetail, clientLogs, allLogs, sim, mkt] =
      await Promise.all([
        apiClient.getClients(),
        apiClient.getFleetPortfolios(),
        apiClient.getComplianceSummary(),
        apiClient.getPortfolioDetail(targetClientId),
        apiClient.getClientAudit(targetClientId),
        apiClient.getAllAudit({ limit: 250 }),
        apiClient.getCurrentSimulation(),
        apiClient.getLatestMarket(),
      ]);
    setClients(clientList);
    setFleet(fleetList);
    setCompliance(comp);
    setDetail(clientDetail);
    setAuditLogs(clientLogs);
    setGlobalAuditLogs(allLogs);
    setSimSummary(sim);
    setMarket(mkt);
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
      if (maxSteps !== undefined) {
        const summary = await apiClient.startSimulation(maxSteps);
        setSimSummary(summary);
      } else {
        // Chunk full-horizon runs into 30-day batches so Render free-tier HTTP requests never time out
        let current = await apiClient.getCurrentSimulation();
        setSimSummary(current);
        while (
          current.status !== "COMPLETED" &&
          current.status !== "PAUSED" &&
          current.trading_days_processed < current.total_trading_days
        ) {
          current = await apiClient.startSimulation(30);
          setSimSummary(current);
        }
      }
      await refreshAll(selectedClientId);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Simulation run failed");
    } finally {
      setBusy(false);
    }
  }

  async function handlePauseSimulation() {
    try {
      setBusy(true);
      setError(null);
      await apiClient.pauseSimulation();
      await refreshAll(selectedClientId);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to pause simulation");
    } finally {
      setBusy(false);
    }
  }

  async function handleResumeSimulation() {
    try {
      setBusy(true);
      setError(null);
      await apiClient.resumeSimulation();
      await refreshAll(selectedClientId);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to resume simulation");
    } finally {
      setBusy(false);
    }
  }

  async function handleResetSimulation(opts?: {
    seed?: number;
    client_count?: number;
    trading_days?: number;
  }) {
    try {
      setBusy(true);
      setError(null);
      const summary = await apiClient.resetSimulation(opts);
      setSimSummary(summary);
      setSelectedClientId("CLIENT-001");
      await refreshAll("CLIENT-001");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to reset simulation");
    } finally {
      setBusy(false);
    }
  }

  async function handleCreateClient(payload: ClientCreatePayload) {
    setBusy(true);
    try {
      const created = await apiClient.createClient(payload);
      setSelectedClientId(created.client_id);
      await refreshAll(created.client_id);
    } finally {
      setBusy(false);
    }
  }

  async function handleTestOrder(payload: {
    client_id: string;
    ticker: string;
    side: "BUY" | "SELL";
    quantity: string;
    idempotency_key?: string;
  }): Promise<ExecutionOutcome> {
    setBusy(true);
    try {
      const outcome = await apiClient.submitTestOrder(payload);
      await refreshAll(selectedClientId);
      return outcome;
    } finally {
      setBusy(false);
    }
  }

  async function handleStressTest(shockPct: number, steps: number): Promise<StressTestResponse> {
    setBusy(true);
    try {
      const res = await apiClient.runStressTest({ shock_pct: shockPct, steps });
      setSimSummary(res.summary);
      await refreshAll(selectedClientId);
      return res;
    } finally {
      setBusy(false);
    }
  }

  const isConnected = !error && (clients.length > 0 || detail !== null || compliance !== null);
  const progressPct =
    simSummary && simSummary.total_trading_days > 0
      ? Math.round((simSummary.trading_days_processed / simSummary.total_trading_days) * 100)
      : 0;

  return (
    <div className="min-h-screen bg-white text-ink flex flex-col">
      {/* Top Enterprise Header */}
      <header className="sticky top-0 z-20 bg-white/95 backdrop-blur border-b border-slate-200/80">
        <div className="max-w-[1440px] mx-auto px-6 h-16 flex items-center justify-between gap-4">
          <div className="flex items-center gap-6">
            <div className="flex items-center gap-2.5">
              <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-ink text-white font-bold text-sm">
                M
              </span>
              <div className="leading-tight">
                <span className="font-extrabold tracking-tight text-base text-ink">Mandate</span>
                <span className="font-extrabold tracking-tight text-base text-coral ml-0.5">OS</span>
                <span className="hidden xl:inline-block ml-2 text-[11px] font-medium px-2 py-0.5 rounded-full bg-mist text-muted">
                  50-Client Autonomous Portfolio
                </span>
              </div>
            </div>

            <nav className="hidden lg:flex items-center gap-1">
              {[
                { id: "overview", label: "Overview", icon: Activity },
                { id: "clients", label: "50 Mandates", icon: Users },
                { id: "simulation", label: "Orchestration & Stress", icon: Layers },
                { id: "compliance", label: "Compliance & Export", icon: ShieldCheck },
              ].map((item) => {
                const Icon = item.icon;
                const active = activeTab === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => {
                      setActiveTab(item.id as TabKey);
                      document.getElementById(`section-${item.id}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
                    }}
                    className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap transition ${
                      active
                        ? "bg-blush text-coral font-semibold"
                        : "text-muted hover:text-ink hover:bg-mist"
                    }`}
                  >
                    <Icon className="w-3.5 h-3.5 shrink-0" />
                    {item.label}
                  </button>
                );
              })}
            </nav>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <button
              type="button"
              onClick={() => setApiModalOpen(true)}
              className={`inline-flex items-center gap-1.5 text-xs font-mono px-2.5 py-1.5 rounded-full border whitespace-nowrap transition ${
                isConnected
                  ? "bg-emerald-50 text-emerald-800 border-emerald-200 hover:bg-emerald-100"
                  : "bg-amber-50 text-amber-800 border-amber-200 hover:bg-amber-100"
              }`}
              title={`API: ${getApiBaseUrl() || "Not set"} — click to configure`}
            >
              <span
                className={`h-2 w-2 rounded-full shrink-0 ${
                  isConnected ? "bg-emerald-500" : "bg-amber-500"
                }`}
              />
              <span className="hidden sm:inline">{isConnected ? "Engine Online" : "Configure API"}</span>
              <Settings2 className="w-3 h-3 opacity-70 shrink-0" />
            </button>

            <button
              type="button"
              disabled={busy || simSummary?.status === "COMPLETED"}
              onClick={() => handleRunBatch(30)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold whitespace-nowrap bg-coral text-white hover:bg-coralDark disabled:opacity-50 transition shadow-sm"
            >
              <Play className="w-3.5 h-3.5 shrink-0" /> Step 30d
            </button>
            <button
              type="button"
              disabled={busy || simSummary?.status === "COMPLETED"}
              onClick={() => handleRunBatch()}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold whitespace-nowrap bg-ink text-white hover:bg-slate-800 disabled:opacity-50 transition"
            >
              <RotateCcw className="w-3.5 h-3.5 shrink-0" /> Run 504d
            </button>
            {simSummary?.status === "PAUSED" ? (
              <button
                type="button"
                disabled={busy}
                onClick={handleResumeSimulation}
                className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold whitespace-nowrap bg-emerald-700 text-white hover:bg-emerald-800 disabled:opacity-50 transition"
              >
                <Play className="w-3.5 h-3.5 shrink-0" /> Resume
              </button>
            ) : (
              simSummary &&
              simSummary.status !== "COMPLETED" && (
                <button
                  type="button"
                  disabled={busy}
                  onClick={handlePauseSimulation}
                  className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap border border-slate-300 text-ink hover:bg-mist disabled:opacity-50 transition"
                >
                  <Pause className="w-3.5 h-3.5 shrink-0" /> Pause
                </button>
              )
            )}
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-[1440px] w-full mx-auto px-6 py-7 space-y-6">
        {/* Editorial Hero Banner */}
        <section className="relative overflow-hidden rounded-3xl border border-slate-200/80 bg-gradient-to-br from-blush via-white to-iris/60 p-6 lg:p-8">
          <div className="relative z-10 flex flex-col lg:flex-row lg:items-end justify-between gap-6">
            <div className="max-w-2xl space-y-2">
              <div className="flex flex-wrap items-center gap-2">
                <p className="text-xs font-bold uppercase tracking-[0.16em] text-coral">
                  Autonomous Multi-Agent Portfolio Orchestration
                </p>
                {simSummary && (
                  <span className="text-[11px] font-mono font-semibold px-2.5 py-0.5 rounded-full bg-white border border-slate-200 text-ink">
                    {simSummary.trading_days_processed}/{simSummary.total_trading_days} days ({progressPct}%) ·{" "}
                    {simSummary.status}
                  </span>
                )}
              </div>
              <h1 className="text-2xl sm:text-4xl font-extrabold tracking-tight text-ink leading-[1.15]">
                Built for Mandates.{" "}
                <span className="text-coral">Designed for Zero-Breach Trust.</span>
              </h1>
              <p className="text-sm text-muted max-w-xl">
                Continuous asset allocation across {clients.length || 50} distinct client accounts over a
                simulated 504-trading-day horizon with deterministic pre-trade compliance.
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
                onClick={() =>
                  refreshAll(selectedClientId).catch((e: unknown) => {
                    setError(e instanceof Error ? e.message : "Refresh failed");
                  })
                }
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold bg-mist hover:bg-slate-200/70 text-ink transition"
                title="Refresh live state"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${busy ? "animate-spin" : ""}`} /> Sync
              </button>
            </div>
          </div>

          {/* 4-Stage Orchestration Strip */}
          <div className="relative z-10 mt-6 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
            {ORCHESTRATION_STAGES.map((stage, idx) => (
              <div key={stage.step} className={`rounded-2xl border p-4 ${stage.tone} transition`}>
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
              <p className="font-semibold">Backend Connection Diagnostic</p>
              <p className="font-mono text-xs break-all">{error}</p>
            </div>
            <div className="flex items-center gap-2 shrink-0">
              <button
                type="button"
                onClick={() => setApiModalOpen(true)}
                className="px-3.5 py-2 rounded-lg border border-red-300 bg-white text-red-900 text-xs font-semibold hover:bg-red-100 transition"
              >
                Configure Render URL
              </button>
              <button
                type="button"
                onClick={() =>
                  refreshAll(selectedClientId).catch((e: unknown) => {
                    setError(e instanceof Error ? e.message : "Retry failed");
                  })
                }
                className="px-3.5 py-2 rounded-lg bg-red-900 text-white text-xs font-semibold hover:bg-red-800 transition"
              >
                Retry Connection
              </button>
            </div>
          </div>
        )}

        {/* Mobile Tab Switcher */}
        <div className="flex md:hidden gap-1.5 overflow-x-auto pb-1">
          {[
            { id: "overview", label: "Overview" },
            { id: "clients", label: "50 Mandates" },
            { id: "simulation", label: "Orchestration & Market" },
            { id: "compliance", label: "Compliance & Audit" },
          ].map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => {
                setActiveTab(t.id as TabKey);
                document.getElementById(`section-${t.id}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
              }}
              className={`px-3.5 py-2 rounded-lg text-xs font-semibold whitespace-nowrap ${
                activeTab === t.id ? "bg-coral text-white" : "bg-mist text-muted"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        {/* Enterprise Scrolling Sections */}
        <section id="section-overview" className="scroll-mt-24">
          <OverviewView
            detail={detail}
            compliance={compliance}
            selectedClientId={selectedClientId}
          />
        </section>

        <section id="section-clients" className="scroll-mt-24 pt-4 border-t border-slate-200/70">
          <ClientsAndPolicyView
            fleet={fleet}
            selectedClientId={selectedClientId}
            onSelectClient={(cid) => {
              setSelectedClientId(cid);
              document.getElementById("section-overview")?.scrollIntoView({ behavior: "smooth", block: "start" });
            }}
            onCreateClient={handleCreateClient}
            busy={busy}
          />
        </section>

        <section id="section-simulation" className="scroll-mt-24 pt-4 border-t border-slate-200/70">
          <SimulationControlView
            simSummary={simSummary}
            market={market}
            busy={busy}
            onRunBatch={handleRunBatch}
            onPause={handlePauseSimulation}
            onResume={handleResumeSimulation}
            onReset={handleResetSimulation}
            onStressTest={handleStressTest}
          />
        </section>

        <section id="section-compliance" className="scroll-mt-24 pt-4 border-t border-slate-200/70">
          <ComplianceAuditView
            selectedClientId={selectedClientId}
            clients={clients}
            auditLogs={auditLogs}
            globalAuditLogs={globalAuditLogs}
            onTestOrder={handleTestOrder}
            busy={busy}
          />
        </section>
      </main>

      <footer className="border-t border-slate-200/80 bg-mist/60 mt-10">
        <div className="max-w-[1440px] mx-auto px-6 py-5 flex flex-wrap items-center justify-between gap-4 text-xs text-muted">
          <span className="font-semibold text-ink">
            Mandate<span className="text-coral">OS</span> · Autonomous Portfolio Management System
          </span>
          <span className="font-mono">
            50 Client Mandates · 504-Day Horizon · Deterministic Decimal &amp; Compliance Core
          </span>
        </div>
      </footer>

      <EngineConnectionModal
        open={apiModalOpen}
        onClose={() => setApiModalOpen(false)}
        onSaved={() => {
          refreshAll(selectedClientId).catch((e: unknown) => {
            setError(e instanceof Error ? e.message : "Failed to connect");
          });
        }}
      />
    </div>
  );
}

export default App;
