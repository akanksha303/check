import { useMemo, useState } from "react";
import { ShieldCheck, ShieldAlert, Send, CopyCheck, Download } from "lucide-react";
import { apiClient } from "../services/apiClient";
import { AuditLogEntry, ClientSummary, ExecutionOutcome } from "../types/api";

interface ComplianceAuditViewProps {
  selectedClientId: string;
  clients: ClientSummary[];
  auditLogs: AuditLogEntry[];
  globalAuditLogs: AuditLogEntry[];
  onTestOrder: (payload: {
    client_id: string;
    ticker: string;
    side: "BUY" | "SELL";
    quantity: string;
    idempotency_key?: string;
  }) => Promise<ExecutionOutcome>;
  busy: boolean;
}

const ALL_TICKERS = ["SPY", "QQQ", "TLT", "GLD", "AAPL", "MSFT", "NVDA", "JPM", "XOM", "VNQ"];

export function ComplianceAuditView({
  selectedClientId,
  clients,
  auditLogs,
  globalAuditLogs,
  onTestOrder,
  busy,
}: ComplianceAuditViewProps) {
  const [scope, setScope] = useState<"client" | "all">("client");
  const [eventFilter, setEventFilter] = useState<string>("ALL");

  // Adversarial Order Sandbox State
  const activeClient = clients.find((c) => c.client_id === selectedClientId);
  const firstRestricted = activeClient?.restricted_tickers[0] || "NVDA";
  const firstAllowed =
    ALL_TICKERS.find((t) => !(activeClient?.restricted_tickers || []).includes(t)) || "SPY";

  const [testTicker, setTestTicker] = useState(firstRestricted);
  const [testSide, setTestSide] = useState<"BUY" | "SELL">("BUY");
  const [testQty, setTestQty] = useState("10");
  const [testIdemKey, setTestIdemKey] = useState(`LAB-${selectedClientId}-001`);
  const [lastOutcome, setLastOutcome] = useState<ExecutionOutcome | null>(null);
  const [testError, setTestError] = useState<string | null>(null);

  const displayedLogs = useMemo(() => {
    const base = scope === "client" ? auditLogs : globalAuditLogs;
    if (eventFilter === "ALL") return base;
    return base.filter((l) => l.event_type === eventFilter);
  }, [scope, auditLogs, globalAuditLogs, eventFilter]);

  async function handleSubmitTestOrder(e: React.FormEvent) {
    e.preventDefault();
    setTestError(null);
    try {
      const outcome = await onTestOrder({
        client_id: selectedClientId,
        ticker: testTicker,
        side: testSide,
        quantity: testQty,
        idempotency_key: testIdemKey.trim() || undefined,
      });
      setLastOutcome(outcome);
    } catch (err: unknown) {
      setTestError(err instanceof Error ? err.message : "Test order submission failed");
    }
  }

  return (
    <div className="space-y-6">
      {/* Adversarial Compliance & Idempotency Sandbox */}
      <section className="rounded-2xl border border-slate-200/90 bg-white p-6 space-y-4 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <span className="text-xs font-mono font-bold text-coral">
              04 · DETERMINISTIC COMPLIANCE LAB
            </span>
            <h2 className="text-lg font-bold text-ink">
              Adversarial Trade &amp; Idempotency Verification ({selectedClientId})
            </h2>
            <p className="text-xs text-muted mt-0.5">
              Inject a restricted asset, cash overdraw, or duplicate idempotency key directly into{" "}
              <code>ExecutionEngine</code> to prove zero breaches and zero double-fills.
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => {
                setTestTicker(firstRestricted);
                setTestSide("BUY");
                setTestQty("10");
                setTestIdemKey(`LAB-${selectedClientId}-REST-${Date.now()}`);
              }}
              className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-red-50 text-red-700 border border-red-200 hover:bg-red-100"
            >
              Preset: Restricted ({firstRestricted})
            </button>
            <button
              type="button"
              onClick={() => {
                setTestTicker(firstAllowed);
                setTestSide("BUY");
                setTestQty("999999");
                setTestIdemKey(`LAB-${selectedClientId}-OVER-${Date.now()}`);
              }}
              className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-amber-50 text-amber-800 border border-amber-200 hover:bg-amber-100"
            >
              Preset: Cash Overdraw
            </button>
            <button
              type="button"
              onClick={() => {
                setTestTicker(firstAllowed);
                setTestSide("BUY");
                setTestQty("5");
                setTestIdemKey(`LAB-${selectedClientId}-REPLAY-1`);
              }}
              className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-iris text-indigo-900 border border-indigo-200 hover:bg-indigo-100"
            >
              Preset: Idempotency Replay
            </button>
          </div>
        </div>

        <form onSubmit={handleSubmitTestOrder} className="grid grid-cols-1 sm:grid-cols-5 gap-3 items-end">
          <div>
            <label className="block text-xs font-semibold text-muted mb-1">Ticker</label>
            <select
              value={testTicker}
              onChange={(e) => setTestTicker(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs font-mono bg-white"
            >
              {ALL_TICKERS.map((t) => {
                const isRestricted = activeClient?.restricted_tickers.includes(t);
                return (
                  <option key={t} value={t}>
                    {t} {isRestricted ? "(RESTRICTED)" : ""}
                  </option>
                );
              })}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-muted mb-1">Side</label>
            <select
              value={testSide}
              onChange={(e) => setTestSide(e.target.value as "BUY" | "SELL")}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs font-mono bg-white"
            >
              <option value="BUY">BUY</option>
              <option value="SELL">SELL</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-muted mb-1">Quantity</label>
            <input
              type="number"
              step="1"
              min="1"
              value={testQty}
              onChange={(e) => setTestQty(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs font-mono"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-muted mb-1">Idempotency Key</label>
            <input
              type="text"
              value={testIdemKey}
              onChange={(e) => setTestIdemKey(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 text-xs font-mono"
            />
          </div>
          <button
            type="submit"
            disabled={busy}
            className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-xl text-xs font-semibold bg-ink text-white hover:bg-slate-800 disabled:opacity-50"
          >
            <Send className="w-3.5 h-3.5" /> Submit to Gate
          </button>
        </form>

        {testError && (
          <p className="text-xs font-mono text-red-700 bg-red-50 border border-red-200 rounded-xl p-3">
            {testError}
          </p>
        )}

        {lastOutcome && (
          <div
            className={`rounded-xl border p-4 text-xs space-y-2 ${
              lastOutcome.duplicate_prevented
                ? "bg-iris/70 border-indigo-200 text-indigo-950"
                : lastOutcome.transaction
                  ? "bg-emerald-50/70 border-emerald-200 text-emerald-950"
                  : "bg-red-50/80 border-red-200 text-red-950"
            }`}
          >
            <div className="flex flex-wrap items-center justify-between gap-2 font-mono font-bold">
              <span className="inline-flex items-center gap-1.5">
                {lastOutcome.duplicate_prevented ? (
                  <>
                    <CopyCheck className="w-4 h-4" /> DUPLICATE PREVENTED (ZERO DOUBLE-FILL)
                  </>
                ) : lastOutcome.transaction ? (
                  <>
                    <ShieldCheck className="w-4 h-4" /> EXECUTED &amp; SETTLED ({lastOutcome.transaction.transaction_id})
                  </>
                ) : (
                  <>
                    <ShieldAlert className="w-4 h-4" /> BLOCKED BY COMPLIANCE / RISK GATE
                  </>
                )}
              </span>
              <span>Order {lastOutcome.order.order_id}</span>
            </div>
            {lastOutcome.order.rejection_reasons.length > 0 && (
              <ul className="list-disc pl-5 font-mono space-y-0.5">
                {lastOutcome.order.rejection_reasons.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
            )}
            <p className="font-mono text-[11px] opacity-80">
              Lifecycle: {lastOutcome.audit_events.join(" → ")}
            </p>
          </div>
        )}
      </section>

      {/* Immutable Audit Ledger */}
      <section className="rounded-2xl border border-slate-200/90 bg-white p-6 space-y-4 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <span className="text-xs font-mono font-bold text-coral">05 · AUDIT LEDGER</span>
            <h2 className="text-lg font-bold text-ink">
              Immutable Audit Trail ({displayedLogs.length} events)
            </h2>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="inline-flex rounded-xl bg-mist p-1 text-xs font-semibold">
              <button
                type="button"
                onClick={() => setScope("client")}
                className={`px-3 py-1 rounded-lg transition ${
                  scope === "client" ? "bg-white text-ink shadow-sm" : "text-muted"
                }`}
              >
                {selectedClientId}
              </button>
              <button
                type="button"
                onClick={() => setScope("all")}
                className={`px-3 py-1 rounded-lg transition ${
                  scope === "all" ? "bg-white text-ink shadow-sm" : "text-muted"
                }`}
              >
                All 50 Accounts
              </button>
            </div>

            <select
              value={eventFilter}
              onChange={(e) => setEventFilter(e.target.value)}
              className="px-3 py-1.5 rounded-xl border border-slate-200 text-xs bg-white"
            >
              <option value="ALL">All Events</option>
              <option value="ORDER_EXECUTED">Executed Only</option>
              <option value="ORDER_REJECTED">Rejected Only</option>
              <option value="DUPLICATE_PREVENTED">Duplicates Prevented</option>
            </select>

            <a
              href={apiClient.getAuditExportUrl({
                format: "csv",
                client_id: scope === "client" ? selectedClientId : undefined,
                event_type: eventFilter,
              })}
              download
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold border border-slate-200 text-ink hover:bg-mist transition"
            >
              <Download className="w-3.5 h-3.5" /> Export CSV
            </a>
            <a
              href={apiClient.getAuditExportUrl({
                format: "json",
                client_id: scope === "client" ? selectedClientId : undefined,
                event_type: eventFilter,
              })}
              download
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold bg-ink text-white hover:bg-slate-800 transition"
            >
              <Download className="w-3.5 h-3.5" /> Export JSON
            </a>
          </div>
        </div>

        <div className="divide-y divide-slate-200/80 text-sm max-h-[480px] overflow-y-auto">
          {displayedLogs.length === 0 ? (
            <p className="text-muted py-6 text-center text-xs">
              No audit events recorded yet for this filter. Step the simulation or run an adversarial test above.
            </p>
          ) : (
            displayedLogs.map((log) => (
              <div key={log.audit_id} className="py-3 flex items-start justify-between gap-4">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`font-mono text-[11px] font-semibold px-2.5 py-0.5 rounded-md ${
                        log.event_type === "ORDER_EXECUTED"
                          ? "bg-emerald-50 text-emerald-800"
                          : log.event_type === "ORDER_REJECTED"
                            ? "bg-red-50 text-red-700"
                            : "bg-iris text-indigo-900"
                      }`}
                    >
                      {log.event_type}
                    </span>
                    <span className="font-mono text-xs font-bold text-ink">{log.client_id}</span>
                    {log.order_id && (
                      <span className="font-mono text-[11px] text-muted">{log.order_id}</span>
                    )}
                  </div>
                  <p className="text-xs text-ink">{log.reason}</p>
                </div>
                <span className="text-[11px] font-mono text-muted shrink-0">{log.actor}</span>
              </div>
            ))
          )}
        </div>
      </section>
    </div>
  );
}
