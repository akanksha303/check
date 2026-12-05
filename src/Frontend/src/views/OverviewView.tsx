import { Lock, ShieldAlert, TrendingUp, Cpu, CheckCircle2 } from "lucide-react";
import { ComplianceSummary, PortfolioDetailResponse } from "../types/api";
import { AllocationChart } from "../components/AllocationChart";
import { NavHistoryChart } from "../components/NavHistoryChart";

interface OverviewViewProps {
  detail: PortfolioDetailResponse | null;
  compliance: ComplianceSummary | null;
  selectedClientId: string;
}

function toNum(value: string | number | null | undefined, fallback = 0): number {
  if (value === null || value === undefined || value === "") return fallback;
  const parsed = typeof value === "number" ? value : Number(value);
  return Number.isFinite(parsed) ? parsed : fallback;
}

export function OverviewView({ detail, compliance, selectedClientId }: OverviewViewProps) {
  const valuation = detail?.valuation ?? null;
  const latestSnap = detail && detail.history.length > 0 ? detail.history[detail.history.length - 1] : null;
  const risk = detail?.risk_assessment ?? null;
  const policy = detail?.policy ?? null;

  const cumReturnPct = valuation ? toNum(valuation.cumulative_return) * 100 : 0;
  const maxDdPct = latestSnap ? toNum(latestSnap.max_drawdown) * 100 : 0;
  const annVolPct =
    latestSnap && latestSnap.annualized_volatility !== null
      ? toNum(latestSnap.annualized_volatility) * 100
      : null;

  return (
    <div className="space-y-6">
      {/* Primary KPI Cards */}
      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-2xl border border-slate-200/90 bg-white p-5 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wider text-muted">Client Total NAV</p>
          <p className="mt-2 text-2xl sm:text-3xl font-extrabold font-mono text-ink">
            ${valuation ? toNum(valuation.total_nav).toLocaleString(undefined, { maximumFractionDigits: 2 }) : "—"}
          </p>
          <p className="mt-1.5 text-xs text-muted font-mono">
            {detail ? `${detail.name} (${selectedClientId})` : `Account: ${selectedClientId}`}
          </p>
        </div>

        <div className="rounded-2xl border border-slate-200/90 bg-blush/60 p-5 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wider text-coral">
            Cumulative Return &amp; Risk
          </p>
          <p className="mt-2 text-2xl sm:text-3xl font-extrabold font-mono text-ink">
            {valuation ? `${cumReturnPct >= 0 ? "+" : ""}${cumReturnPct.toFixed(2)}%` : "—"}
          </p>
          <p className="mt-1.5 text-xs text-muted font-mono">
            Max DD: {maxDdPct.toFixed(2)}% · Vol: {annVolPct !== null ? `${annVolPct.toFixed(2)}%` : "Warmup"}
          </p>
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
          <p className="mt-1.5 text-xs text-muted">Fleet-wide pre-trade enforcement</p>
        </div>

        <div className="rounded-2xl border border-emerald-200/80 bg-emerald-50/50 p-5 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wider text-emerald-800">
            Executed Compliance Violations
          </p>
          <p className="mt-2 text-2xl sm:text-3xl font-extrabold font-mono text-emerald-900">
            {compliance ? toNum(compliance.executed_compliance_violations) : 0}
          </p>
          <p className="mt-1.5 text-xs text-emerald-800/90 inline-flex items-center gap-1">
            <Lock className="w-3 h-3" /> Zero-breach deterministic gate
          </p>
        </div>
      </section>

      {/* Charts Row: 2-Year NAV Curve + Allocation vs Policy Target */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-2xl border border-slate-200/90 bg-white p-6 space-y-4 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <span className="text-xs font-mono font-bold text-coral inline-flex items-center gap-1">
                <TrendingUp className="w-3.5 h-3.5" /> 01 · EQUITY CURVE
              </span>
              <h2 className="text-lg font-bold text-ink">Two-Year NAV Trajectory</h2>
            </div>
            <span className="text-xs font-mono bg-mist border border-slate-200/80 px-3 py-1 rounded-full text-ink">
              {detail ? `${detail.history.length} trading days` : "0 days"}
            </span>
          </div>
          <NavHistoryChart
            history={detail?.history ?? []}
            initialCash={valuation ? toNum(valuation.total_nav) : 100000}
          />
        </div>

        <div className="rounded-2xl border border-slate-200/90 bg-white p-6 space-y-4 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <span className="text-xs font-mono font-bold text-coral">02 · PORTFOLIO STATE</span>
              <h2 className="text-lg font-bold text-ink">
                Actual vs Target Allocation ({valuation?.as_of_date ?? "—"})
              </h2>
            </div>
            {valuation && (
              <span className="text-xs font-mono bg-mist border border-slate-200/80 px-3 py-1 rounded-full text-ink font-medium">
                Cash: {(toNum(valuation.cash_weight) * 100).toFixed(1)}% · Equity:{" "}
                {(toNum(valuation.equity_weight) * 100).toFixed(1)}%
              </span>
            )}
          </div>
          {valuation ? (
            <AllocationChart allocations={valuation.allocations} />
          ) : (
            <div className="h-72 flex items-center justify-center text-sm text-muted">
              Loading portfolio allocation...
            </div>
          )}
        </div>
      </section>

      {/* Policy Envelope + Multi-Agent Trace */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-2xl border border-slate-200/90 bg-white p-6 space-y-4 shadow-sm">
          <div className="flex items-center justify-between">
            <div>
              <span className="text-xs font-mono font-bold text-coral">03 · MANDATE GUARDRAILS</span>
              <h2 className="text-lg font-bold text-ink">Investment Policy &amp; Risk Limits</h2>
            </div>
            {policy && (
              <span className="text-xs font-mono font-bold uppercase px-2.5 py-1 rounded-full bg-iris text-indigo-900">
                {policy.risk_profile}
              </span>
            )}
          </div>

          {policy ? (
            <div className="space-y-4">
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
                <div className="rounded-xl bg-mist p-3">
                  <p className="text-muted">Max Equity Ceiling</p>
                  <p className="font-mono text-base font-bold text-ink mt-0.5">
                    {(toNum(policy.max_equity_weight) * 100).toFixed(0)}%
                  </p>
                </div>
                <div className="rounded-xl bg-mist p-3">
                  <p className="text-muted">Min Cash Floor</p>
                  <p className="font-mono text-base font-bold text-ink mt-0.5">
                    {(toNum(policy.min_cash_weight) * 100).toFixed(0)}%
                  </p>
                </div>
                <div className="rounded-xl bg-mist p-3">
                  <p className="text-muted">Max Position Cap</p>
                  <p className="font-mono text-base font-bold text-ink mt-0.5">
                    {(toNum(policy.max_single_position_weight) * 100).toFixed(0)}%
                  </p>
                </div>
                <div className="rounded-xl bg-mist p-3">
                  <p className="text-muted">Max Sector Cap</p>
                  <p className="font-mono text-base font-bold text-ink mt-0.5">
                    {(toNum(policy.max_sector_weight) * 100).toFixed(0)}%
                  </p>
                </div>
                <div className="rounded-xl bg-mist p-3">
                  <p className="text-muted">Daily Turnover Cap</p>
                  <p className="font-mono text-base font-bold text-ink mt-0.5">
                    {(toNum(policy.max_daily_turnover_weight) * 100).toFixed(0)}%
                  </p>
                </div>
                <div className="rounded-xl bg-mist p-3">
                  <p className="text-muted">Risk Score</p>
                  <p className="font-mono text-base font-bold text-ink mt-0.5">
                    {risk ? `${toNum(risk.risk_score).toFixed(1)} / 100` : "—"}
                  </p>
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="font-semibold text-muted">Restricted Tickers:</span>
                {policy.restricted_tickers.length === 0 ? (
                  <span className="text-muted">None</span>
                ) : (
                  policy.restricted_tickers.map((t) => (
                    <span
                      key={t}
                      className="inline-flex items-center gap-1 font-mono font-semibold px-2.5 py-0.5 rounded-full bg-red-50 text-red-700 border border-red-200"
                    >
                      <ShieldAlert className="w-3 h-3" /> {t}
                    </span>
                  ))
                )}
              </div>
            </div>
          ) : (
            <p className="text-sm text-muted">Loading mandate policy...</p>
          )}
        </div>

        <div className="rounded-2xl border border-slate-200/90 bg-white p-6 space-y-4 shadow-sm">
          <div className="flex items-center justify-between">
            <div>
              <span className="text-xs font-mono font-bold text-coral inline-flex items-center gap-1">
                <Cpu className="w-3.5 h-3.5" /> 04 · LANGGRAPH TRACE
              </span>
              <h2 className="text-lg font-bold text-ink">Latest Multi-Agent Decision Flow</h2>
            </div>
            {risk && (
              <span
                className={`text-xs font-mono font-semibold px-2.5 py-1 rounded-full ${
                  risk.passed
                    ? "bg-emerald-50 text-emerald-800 border border-emerald-200"
                    : "bg-amber-50 text-amber-800 border border-amber-200"
                }`}
              >
                {risk.passed ? "RISK PASSED" : "RISK FLAGGED"}
              </span>
            )}
          </div>

          {detail && detail.latest_trace.length > 0 ? (
            <ol className="space-y-2.5">
              {detail.latest_trace.map((step, idx) => (
                <li
                  key={idx}
                  className="flex items-start gap-3 rounded-xl bg-mist/70 border border-slate-200/70 px-3.5 py-2.5 text-xs font-mono text-ink"
                >
                  <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                  <span>{step}</span>
                </li>
              ))}
            </ol>
          ) : (
            <div className="rounded-xl border border-dashed border-slate-200 p-5 text-xs text-muted">
              Run at least 1 trading day to inspect the 4-node LangGraph agent trace (
              <code>market_intel → portfolio_manager → risk_analyst → execution_agent</code>).
            </div>
          )}
        </div>
      </section>

      {/* Holdings & Drift Table */}
      <section className="rounded-2xl border border-slate-200/90 bg-white overflow-hidden shadow-sm">
        <div className="px-6 py-4 border-b border-slate-200/80 flex flex-wrap items-center justify-between gap-2">
          <div>
            <span className="text-xs font-mono font-bold text-coral">05 · POSITION LEDGER</span>
            <h2 className="text-lg font-bold text-ink">
              Active Holdings &amp; Policy Drift ({detail?.holdings.length ?? 0} positions)
            </h2>
          </div>
          {valuation && (
            <span className="text-xs font-mono text-muted">
              Cash Balance: ${toNum(valuation.cash_balance).toLocaleString()} · Positions: $
              {toNum(valuation.positions_value).toLocaleString()}
            </span>
          )}
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-mist text-muted text-xs uppercase tracking-wider">
              <tr>
                <th className="px-5 py-3">Ticker</th>
                <th className="px-5 py-3">Sector</th>
                <th className="px-5 py-3 text-right">Shares</th>
                <th className="px-5 py-3 text-right">Avg Cost</th>
                <th className="px-5 py-3 text-right">Price</th>
                <th className="px-5 py-3 text-right">Market Value</th>
                <th className="px-5 py-3 text-right">Actual %</th>
                <th className="px-5 py-3 text-right">Target %</th>
                <th className="px-5 py-3 text-right">Unrealized P&amp;L</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200/80">
              {!detail || detail.holdings.length === 0 ? (
                <tr>
                  <td colSpan={9} className="px-5 py-8 text-center text-muted text-sm">
                    100% cash position. Advance the simulation clock to allocate into approved assets.
                  </td>
                </tr>
              ) : (
                detail.holdings.map((h) => {
                  const alloc = valuation?.allocations.find((a) => a.ticker === h.ticker);
                  const pnl = toNum(h.unrealized_pnl);
                  return (
                    <tr key={h.ticker} className="hover:bg-mist/50">
                      <td className="px-5 py-3 font-mono font-bold text-ink">{h.ticker}</td>
                      <td className="px-5 py-3 text-muted text-xs">{h.sector}</td>
                      <td className="px-5 py-3 font-mono text-right">{toNum(h.quantity).toFixed(4)}</td>
                      <td className="px-5 py-3 font-mono text-right">${toNum(h.avg_cost).toFixed(2)}</td>
                      <td className="px-5 py-3 font-mono text-right">${toNum(h.current_price).toFixed(2)}</td>
                      <td className="px-5 py-3 font-mono text-right font-semibold">
                        ${toNum(h.market_value).toLocaleString()}
                      </td>
                      <td className="px-5 py-3 font-mono text-right">
                        {alloc ? `${(toNum(alloc.weight) * 100).toFixed(2)}%` : "—"}
                      </td>
                      <td className="px-5 py-3 font-mono text-right text-muted">
                        {alloc?.target_weight !== null && alloc?.target_weight !== undefined
                          ? `${(toNum(alloc.target_weight) * 100).toFixed(2)}%`
                          : "—"}
                      </td>
                      <td
                        className={`px-5 py-3 font-mono text-right font-semibold ${
                          pnl >= 0 ? "text-emerald-700" : "text-red-700"
                        }`}
                      >
                        {pnl >= 0 ? "+" : ""}${pnl.toLocaleString(undefined, { maximumFractionDigits: 2 })}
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
