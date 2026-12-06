import { useState } from "react";
import { Play, Pause, RotateCcw, FastForward, RefreshCw, Zap, ShieldCheck } from "lucide-react";
import { MarketLatestResponse, SimulationSummary, StressTestResponse } from "../types/api";

interface SimulationControlViewProps {
  simSummary: SimulationSummary | null;
  market: MarketLatestResponse | null;
  busy: boolean;
  onRunBatch: (maxSteps?: number) => void;
  onPause: () => void;
  onResume: () => void;
  onReset: (opts?: { seed?: number; client_count?: number; trading_days?: number }) => void;
  onStressTest: (shockPct: number, steps: number) => Promise<StressTestResponse>;
}

export function SimulationControlView({
  simSummary,
  market,
  busy,
  onRunBatch,
  onPause,
  onResume,
  onReset,
  onStressTest,
}: SimulationControlViewProps) {
  const [seed, setSeed] = useState("42");
  const [clientCount, setClientCount] = useState("50");
  const [tradingDays, setTradingDays] = useState("504");
  const [stressResult, setStressResult] = useState<StressTestResponse | null>(null);
  const [stressError, setStressError] = useState<string | null>(null);

  async function triggerStress(shockPct: number, steps = 5) {
    setStressError(null);
    try {
      const res = await onStressTest(shockPct, steps);
      setStressResult(res);
    } catch (err: unknown) {
      setStressError(err instanceof Error ? err.message : "Stress test failed");
    }
  }

  const progress =
    simSummary && simSummary.total_trading_days > 0
      ? Math.round((simSummary.trading_days_processed / simSummary.total_trading_days) * 100)
      : 0;

  return (
    <div className="space-y-6">
      {/* Virtual Clock & Controls */}
      <section className="rounded-2xl border border-slate-200/90 bg-white p-6 space-y-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <span className="text-xs font-mono font-bold text-coral">03 · ORCHESTRATION CLOCK</span>
            <h2 className="text-lg font-bold text-ink">Two-Year Multi-Agent Simulation Runner</h2>
            <p className="text-xs text-muted mt-0.5">
              Executes LangGraph (<code>market_intel → portfolio_manager → risk_analyst → execution_agent</code>)
              independently per client account.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={busy}
              onClick={() => onRunBatch(1)}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold border border-slate-200 hover:bg-mist disabled:opacity-50"
            >
              <Play className="w-3.5 h-3.5" /> Step 1 Day
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => onRunBatch(30)}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold border border-slate-200 hover:bg-mist disabled:opacity-50"
            >
              <FastForward className="w-3.5 h-3.5" /> Step 30 Days
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => onRunBatch(120)}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold bg-coral text-white hover:bg-coralDark disabled:opacity-50"
            >
              <FastForward className="w-3.5 h-3.5" /> Step 120 Days
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => onRunBatch()}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold bg-ink text-white hover:bg-slate-800 disabled:opacity-50"
            >
              <RotateCcw className="w-3.5 h-3.5" /> Complete Horizon
            </button>
            {simSummary?.status === "PAUSED" ? (
              <button
                type="button"
                disabled={busy}
                onClick={onResume}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold bg-emerald-700 text-white hover:bg-emerald-800 disabled:opacity-50"
              >
                <Play className="w-3.5 h-3.5" /> Resume
              </button>
            ) : (
              <button
                type="button"
                disabled={busy || simSummary?.status === "COMPLETED"}
                onClick={onPause}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold border border-slate-300 hover:bg-mist disabled:opacity-50"
              >
                <Pause className="w-3.5 h-3.5" /> Pause
              </button>
            )}
          </div>
        </div>

        {/* Progress Bar */}
        {simSummary && (
          <div className="space-y-2">
            <div className="flex items-center justify-between text-xs font-mono">
              <span className="text-muted">
                Simulation <strong className="text-ink">{simSummary.simulation_id}</strong> ·{" "}
                <span className="text-coral font-bold">{simSummary.status}</span>
              </span>
              <span className="text-ink font-semibold">
                {simSummary.trading_days_processed} / {simSummary.total_trading_days} days ({progress}%)
              </span>
            </div>
            <div className="h-2.5 w-full rounded-full bg-mist overflow-hidden">
              <div
                className="h-full rounded-full bg-coral transition-all duration-300"
                style={{ width: `${progress}%` }}
              />
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 pt-2 text-xs">
              <div className="rounded-xl bg-mist p-3">
                <p className="text-muted">Clients</p>
                <p className="font-mono text-sm font-bold text-ink mt-0.5">{simSummary.client_count}</p>
              </div>
              <div className="rounded-xl bg-mist p-3">
                <p className="text-muted">Orders Evaluated</p>
                <p className="font-mono text-sm font-bold text-ink mt-0.5">
                  {simSummary.total_orders_evaluated}
                </p>
              </div>
              <div className="rounded-xl bg-mist p-3">
                <p className="text-muted">Executed / Rejected</p>
                <p className="font-mono text-sm font-bold text-ink mt-0.5">
                  {simSummary.total_orders_executed} / {simSummary.total_orders_rejected}
                </p>
              </div>
              <div className="rounded-xl bg-mist p-3">
                <p className="text-muted">Mean Return</p>
                <p className="font-mono text-sm font-bold text-ink mt-0.5">
                  {(Number(simSummary.mean_cumulative_return) * 100).toFixed(2)}%
                </p>
              </div>
              <div className="rounded-xl bg-mist p-3">
                <p className="text-muted">Avg Final NAV</p>
                <p className="font-mono text-sm font-bold text-ink mt-0.5">
                  ${Number(simSummary.average_final_nav).toLocaleString()}
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Deterministic Reset Bar */}
        <div className="pt-3 border-t border-slate-200/80 flex flex-wrap items-end justify-between gap-3">
          <div className="flex flex-wrap items-center gap-3 text-xs">
            <div>
              <label className="block text-[11px] font-semibold text-muted mb-1">Seed</label>
              <input
                type="number"
                value={seed}
                onChange={(e) => setSeed(e.target.value)}
                className="w-20 px-2.5 py-1.5 rounded-lg border border-slate-200 font-mono"
              />
            </div>
            <div>
              <label className="block text-[11px] font-semibold text-muted mb-1">Clients</label>
              <input
                type="number"
                min="1"
                max="200"
                value={clientCount}
                onChange={(e) => setClientCount(e.target.value)}
                className="w-20 px-2.5 py-1.5 rounded-lg border border-slate-200 font-mono"
              />
            </div>
            <div>
              <label className="block text-[11px] font-semibold text-muted mb-1">Trading Days</label>
              <input
                type="number"
                min="10"
                max="1008"
                value={tradingDays}
                onChange={(e) => setTradingDays(e.target.value)}
                className="w-24 px-2.5 py-1.5 rounded-lg border border-slate-200 font-mono"
              />
            </div>
          </div>

          <button
            type="button"
            disabled={busy}
            onClick={() =>
              onReset({
                seed: Number(seed) || 42,
                client_count: Number(clientCount) || 50,
                trading_days: Number(tradingDays) || 504,
              })
            }
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold border border-slate-300 text-ink hover:bg-mist disabled:opacity-50"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Reset Simulation
          </button>
        </div>

        {/* Portfolio Stress-Test Presets */}
        <div className="pt-4 border-t border-slate-200/80 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <span className="text-xs font-mono font-bold text-coral inline-flex items-center gap-1">
                <Zap className="w-3.5 h-3.5" /> ADVERSARIAL STRESS-TEST PRESETS
              </span>
              <p className="text-xs text-muted mt-0.5">
                Inject a synthetic market shock into upcoming trading days to verify zero compliance breaches under extreme stress.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                disabled={busy || simSummary?.status === "COMPLETED"}
                onClick={() => triggerStress(-0.2, 5)}
                className="px-3 py-1.5 rounded-xl text-xs font-semibold bg-blush text-coralDark border border-coral/30 hover:bg-coral/15 disabled:opacity-50 transition"
              >
                -20% Market Crash (5d)
              </button>
              <button
                type="button"
                disabled={busy || simSummary?.status === "COMPLETED"}
                onClick={() => triggerStress(-0.35, 5)}
                className="px-3 py-1.5 rounded-xl text-xs font-semibold bg-red-50 text-red-700 border border-red-200 hover:bg-red-100 disabled:opacity-50 transition"
              >
                -35% Severe Shock (5d)
              </button>
              <button
                type="button"
                disabled={busy || simSummary?.status === "COMPLETED"}
                onClick={() => triggerStress(0.15, 5)}
                className="px-3 py-1.5 rounded-xl text-xs font-semibold bg-iris text-indigo-900 border border-indigo-200 hover:bg-indigo-100 disabled:opacity-50 transition"
              >
                +15% Volatility Spike (5d)
              </button>
            </div>
          </div>

          {stressError && (
            <p className="text-xs font-mono text-red-700 bg-red-50 border border-red-200 rounded-xl p-3">
              {stressError}
            </p>
          )}

          {stressResult && (
            <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-3.5 text-xs flex flex-wrap items-center justify-between gap-2 text-emerald-950">
              <span className="inline-flex items-center gap-1.5 font-mono font-bold">
                <ShieldCheck className="w-4 h-4 text-emerald-700" />
                Stress Test Complete ({(stressResult.shock_pct * 100).toFixed(0)}% shock · {stressResult.steps_run}d):{" "}
                {stressResult.executed_compliance_violations} Compliance Violations
              </span>
              <span className="font-mono text-emerald-800">
                Evaluated: {stressResult.orders_evaluated_delta} · Executed: {stressResult.orders_executed_delta} · Rejected:{" "}
                {stressResult.orders_rejected_delta}
              </span>
            </div>
          )}
        </div>
      </section>

      {/* Live Point-in-Time Market Intelligence */}
      <section className="rounded-2xl border border-slate-200/90 bg-white overflow-hidden shadow-sm">
        <div className="px-6 py-4 border-b border-slate-200/80 flex flex-wrap items-center justify-between gap-2">
          <div>
            <span className="text-xs font-mono font-bold text-coral">04 · MARKET INTELLIGENCE</span>
            <h2 className="text-lg font-bold text-ink">
              Point-in-Time Asset Universe ({market?.as_of_date ?? "—"})
            </h2>
          </div>
          {market && (
            <span className="text-xs font-mono font-bold uppercase px-3 py-1 rounded-full bg-iris text-indigo-900">
              Regime: {market.market_regime.replace("_", " ")}
            </span>
          )}
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-mist text-muted text-xs uppercase tracking-wider">
              <tr>
                <th className="px-5 py-3">Ticker</th>
                <th className="px-5 py-3">Sector</th>
                <th className="px-5 py-3 text-right">Close Price</th>
                <th className="px-5 py-3 text-right">1D Return</th>
                <th className="px-5 py-3 text-right">SMA-20</th>
                <th className="px-5 py-3 text-right">SMA-50</th>
                <th className="px-5 py-3 text-right">20D Vol</th>
                <th className="px-5 py-3">Signal</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200/80">
              {!market ? (
                <tr>
                  <td colSpan={8} className="px-5 py-6 text-center text-muted text-xs">
                    Loading market universe...
                  </td>
                </tr>
              ) : (
                market.assets.map((asset) => {
                  const retPct = asset.daily_return * 100;
                  return (
                    <tr key={asset.ticker} className="hover:bg-mist/50">
                      <td className="px-5 py-3">
                        <span className="font-mono font-bold text-ink">{asset.ticker}</span>
                        <span className="ml-2 text-[10px] uppercase text-muted">{asset.asset_class}</span>
                      </td>
                      <td className="px-5 py-3 text-xs text-muted">{asset.sector}</td>
                      <td className="px-5 py-3 font-mono text-right font-semibold">
                        ${Number(asset.price).toFixed(2)}
                      </td>
                      <td
                        className={`px-5 py-3 font-mono text-right ${
                          retPct >= 0 ? "text-emerald-700" : "text-red-700"
                        }`}
                      >
                        {retPct >= 0 ? "+" : ""}
                        {retPct.toFixed(2)}%
                      </td>
                      <td className="px-5 py-3 font-mono text-right text-xs text-muted">
                        {asset.sma_20 !== null ? `$${asset.sma_20.toFixed(2)}` : "Warmup"}
                      </td>
                      <td className="px-5 py-3 font-mono text-right text-xs text-muted">
                        {asset.sma_50 !== null ? `$${asset.sma_50.toFixed(2)}` : "Warmup"}
                      </td>
                      <td className="px-5 py-3 font-mono text-right text-xs text-muted">
                        {asset.volatility_20d !== null
                          ? `${(asset.volatility_20d * 100).toFixed(1)}%`
                          : "Warmup"}
                      </td>
                      <td className="px-5 py-3">
                        <span
                          className={`inline-block text-[11px] font-mono font-semibold px-2.5 py-0.5 rounded-full ${
                            asset.signal === "BULLISH"
                              ? "bg-emerald-50 text-emerald-800"
                              : asset.signal === "BEARISH"
                                ? "bg-red-50 text-red-700"
                                : "bg-slate-100 text-slate-700"
                          }`}
                        >
                          {asset.signal}
                        </span>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
