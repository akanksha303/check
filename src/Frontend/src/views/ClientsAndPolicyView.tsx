import { useMemo, useState } from "react";
import { Plus, Search, X } from "lucide-react";
import { ClientCreatePayload, FleetPortfolioSummary, RiskProfile } from "../types/api";

interface ClientsAndPolicyViewProps {
  fleet: FleetPortfolioSummary[];
  selectedClientId: string;
  onSelectClient: (clientId: string) => void;
  onCreateClient: (payload: ClientCreatePayload) => Promise<void>;
  busy: boolean;
}

const ALL_TICKERS = ["SPY", "QQQ", "TLT", "GLD", "AAPL", "MSFT", "NVDA", "JPM", "XOM", "VNQ"];

function toNum(v: string | number | null | undefined, fallback = 0): number {
  if (v === null || v === undefined || v === "") return fallback;
  const n = typeof v === "number" ? v : Number(v);
  return Number.isFinite(n) ? n : fallback;
}

export function ClientsAndPolicyView({
  fleet,
  selectedClientId,
  onSelectClient,
  onCreateClient,
  busy,
}: ClientsAndPolicyViewProps) {
  const [search, setSearch] = useState("");
  const [profileFilter, setProfileFilter] = useState<"all" | RiskProfile>("all");
  const [sortBy, setSortBy] = useState<"client_id" | "total_nav" | "return" | "drawdown">("client_id");
  const [showCreate, setShowCreate] = useState(false);

  // New Client Modal State
  const [newId, setNewId] = useState(`CLIENT-${String(fleet.length + 1).padStart(3, "0")}`);
  const [newName, setNewName] = useState("Custom Institutional Mandate");
  const [newCash, setNewCash] = useState("250000");
  const [newProfile, setNewProfile] = useState<RiskProfile>("moderate");
  const [newMaxEquity, setNewMaxEquity] = useState("0.60");
  const [newMinCash, setNewMinCash] = useState("0.15");
  const [newMaxPos, setNewMaxPos] = useState("0.20");
  const [newRestricted, setNewRestricted] = useState<string[]>(["NVDA"]);
  const [createErr, setCreateErr] = useState<string | null>(null);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    const list = fleet.filter((c) => {
      if (profileFilter !== "all" && c.risk_profile !== profileFilter) return false;
      if (q && !c.client_id.toLowerCase().includes(q) && !c.name.toLowerCase().includes(q)) return false;
      return true;
    });
    return [...list].sort((a, b) => {
      if (sortBy === "total_nav") return toNum(b.total_nav) - toNum(a.total_nav);
      if (sortBy === "return") return toNum(b.cumulative_return) - toNum(a.cumulative_return);
      if (sortBy === "drawdown") return toNum(b.max_drawdown) - toNum(a.max_drawdown);
      return a.client_id.localeCompare(b.client_id);
    });
  }, [fleet, search, profileFilter, sortBy]);

  const totalAum = useMemo(
    () => fleet.reduce((acc, c) => acc + toNum(c.total_nav), 0),
    [fleet]
  );
  const avgReturnPct = useMemo(() => {
    if (fleet.length === 0) return 0;
    const sum = fleet.reduce((acc, c) => acc + toNum(c.cumulative_return) * 100, 0);
    return sum / fleet.length;
  }, [fleet]);

  function toggleRestricted(ticker: string) {
    setNewRestricted((prev) =>
      prev.includes(ticker) ? prev.filter((t) => t !== ticker) : [...prev, ticker]
    );
  }

  async function handleCreateSubmit(e: React.FormEvent) {
    e.preventDefault();
    setCreateErr(null);
    const maxEq = Number(newMaxEquity);
    const minCsh = Number(newMinCash);
    if (maxEq + minCsh > 1) {
      setCreateErr("Policy invariant violation: min_cash_weight + max_equity_weight cannot exceed 1.00");
      return;
    }
    try {
      await onCreateClient({
        client_id: newId.trim().toUpperCase(),
        name: newName.trim(),
        initial_cash: newCash.trim(),
        policy: {
          policy_id: `POL-${newId.trim().toUpperCase()}`,
          risk_profile: newProfile,
          max_equity_weight: newMaxEquity,
          min_cash_weight: newMinCash,
          max_single_position_weight: newMaxPos,
          max_sector_weight: "0.45",
          max_daily_turnover_weight: "0.20",
          allowed_tickers: ALL_TICKERS.filter((t) => !newRestricted.includes(t)),
          restricted_tickers: newRestricted,
        },
      });
      setShowCreate(false);
    } catch (err: unknown) {
      setCreateErr(err instanceof Error ? err.message : "Failed to create mandate");
    }
  }

  return (
    <div className="space-y-6">
      {/* Fleet Summary Banner */}
      <section className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wider text-muted">Active Mandates</p>
          <p className="mt-1.5 text-2xl font-extrabold font-mono text-ink">{fleet.length}</p>
        </div>
        <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wider text-muted">Aggregate AUM</p>
          <p className="mt-1.5 text-2xl font-extrabold font-mono text-ink">
            ${totalAum.toLocaleString(undefined, { maximumFractionDigits: 0 })}
          </p>
        </div>
        <div className="rounded-2xl border border-slate-200/90 bg-blush/60 p-4 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wider text-coral">Mean Fleet Return</p>
          <p className="mt-1.5 text-2xl font-extrabold font-mono text-ink">
            {avgReturnPct >= 0 ? "+" : ""}
            {avgReturnPct.toFixed(2)}%
          </p>
        </div>
        <div className="rounded-2xl border border-slate-200/90 bg-white p-4 shadow-sm flex items-center justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-muted">Custom Account</p>
            <p className="text-xs text-muted mt-1">Add client mandate</p>
          </div>
          <button
            type="button"
            disabled={busy}
            onClick={() => {
              setNewId(`CLIENT-${String(fleet.length + 1).padStart(3, "0")}`);
              setCreateErr(null);
              setShowCreate(true);
            }}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold bg-ink text-white hover:bg-slate-800 disabled:opacity-50 transition"
          >
            <Plus className="w-3.5 h-3.5" /> New Mandate
          </button>
        </div>
      </section>

      {/* Filters & Table */}
      <section className="rounded-2xl border border-slate-200/90 bg-white overflow-hidden shadow-sm">
        <div className="px-6 py-4 border-b border-slate-200/80 flex flex-wrap items-center justify-between gap-4">
          <div>
            <span className="text-xs font-mono font-bold text-coral">02 · MANDATE REGISTRY</span>
            <h2 className="text-lg font-bold text-ink">
              Client Accounts ({filtered.length} / {fleet.length})
            </h2>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-muted absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search ID or name..."
                className="pl-8 pr-3 py-1.5 rounded-lg border border-slate-200 text-xs focus:outline-none focus:border-coral"
              />
            </div>

            <select
              value={profileFilter}
              onChange={(e) => setProfileFilter(e.target.value as "all" | RiskProfile)}
              className="px-3 py-1.5 rounded-lg border border-slate-200 text-xs bg-white"
            >
              <option value="all">All Profiles</option>
              <option value="conservative">Conservative</option>
              <option value="moderate">Moderate</option>
              <option value="aggressive">Aggressive</option>
            </select>

            <select
              value={sortBy}
              onChange={(e) =>
                setSortBy(e.target.value as "client_id" | "total_nav" | "return" | "drawdown")
              }
              className="px-3 py-1.5 rounded-lg border border-slate-200 text-xs bg-white"
            >
              <option value="client_id">Sort: Client ID</option>
              <option value="total_nav">Sort: Total NAV</option>
              <option value="return">Sort: Return %</option>
              <option value="drawdown">Sort: Max Drawdown</option>
            </select>
          </div>
        </div>

        <div className="overflow-x-auto max-h-[560px]">
          <table className="w-full text-sm text-left">
            <thead className="bg-mist text-muted text-xs uppercase tracking-wider sticky top-0 z-10">
              <tr>
                <th className="px-4 py-3">Client</th>
                <th className="px-4 py-3">Profile</th>
                <th className="px-4 py-3 text-right">Live NAV</th>
                <th className="px-4 py-3 text-right">Return</th>
                <th className="px-4 py-3 text-right">Cash</th>
                <th className="px-4 py-3 text-right">Equity / Max</th>
                <th className="px-4 py-3 text-right">Max DD</th>
                <th className="px-4 py-3">Restricted</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200/80">
              {filtered.map((c) => {
                const active = c.client_id === selectedClientId;
                const retPct = toNum(c.cumulative_return) * 100;
                return (
                  <tr
                    key={c.client_id}
                    onClick={() => onSelectClient(c.client_id)}
                    className={`cursor-pointer transition ${
                      active ? "bg-blush/80" : "hover:bg-mist/60"
                    }`}
                  >
                    <td className="px-4 py-3">
                      <div className="font-mono font-semibold text-ink">{c.client_id}</div>
                      <div className="text-[11px] text-muted">{c.policy_id}</div>
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-block text-[11px] font-semibold uppercase px-2 py-0.5 rounded-full ${
                          c.risk_profile === "aggressive"
                            ? "bg-coral/15 text-coralDark"
                            : c.risk_profile === "moderate"
                              ? "bg-iris text-indigo-900"
                              : "bg-slate-100 text-slate-700"
                        }`}
                      >
                        {c.risk_profile}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-mono text-right font-semibold text-ink">
                      ${toNum(c.total_nav).toLocaleString(undefined, { maximumFractionDigits: 2 })}
                    </td>
                    <td
                      className={`px-4 py-3 font-mono text-right font-semibold ${
                        retPct >= 0 ? "text-emerald-700" : "text-red-700"
                      }`}
                    >
                      {retPct >= 0 ? "+" : ""}
                      {retPct.toFixed(2)}%
                    </td>
                    <td className="px-4 py-3 font-mono text-right text-ink">
                      ${toNum(c.cash_balance).toLocaleString(undefined, { maximumFractionDigits: 0 })}
                    </td>
                    <td className="px-4 py-3 font-mono text-right text-xs text-ink">
                      {(toNum(c.equity_weight) * 100).toFixed(1)}% /{" "}
                      {(toNum(c.max_equity_weight) * 100).toFixed(0)}%
                    </td>
                    <td className="px-4 py-3 font-mono text-right text-xs text-muted">
                      {(toNum(c.max_drawdown) * 100).toFixed(2)}%
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-coral font-medium">
                      {c.restricted_tickers.join(", ") || "None"}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      {/* Add Mandate Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-50 bg-ink/40 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 max-w-lg w-full p-6 space-y-4 shadow-xl">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-ink">Create Client Mandate</h3>
              <button
                type="button"
                onClick={() => setShowCreate(false)}
                className="p-1.5 rounded-lg hover:bg-mist text-muted"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleCreateSubmit} className="space-y-4 text-sm">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-muted mb-1">Client ID</label>
                  <input
                    required
                    value={newId}
                    onChange={(e) => setNewId(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg border border-slate-200 font-mono text-xs"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-muted mb-1">Initial Cash ($)</label>
                  <input
                    required
                    type="number"
                    min="1000"
                    step="1000"
                    value={newCash}
                    onChange={(e) => setNewCash(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg border border-slate-200 font-mono text-xs"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-muted mb-1">Account Name</label>
                  <input
                    required
                    value={newName}
                    onChange={(e) => setNewName(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg border border-slate-200 text-xs"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-muted mb-1">Risk Profile</label>
                  <select
                    value={newProfile}
                    onChange={(e) => setNewProfile(e.target.value as RiskProfile)}
                    className="w-full px-3 py-2 rounded-lg border border-slate-200 text-xs bg-white"
                  >
                    <option value="conservative">Conservative</option>
                    <option value="moderate">Moderate</option>
                    <option value="aggressive">Aggressive</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-muted mb-1">Max Equity (0-1)</label>
                  <input
                    required
                    type="number"
                    step="0.05"
                    min="0"
                    max="1"
                    value={newMaxEquity}
                    onChange={(e) => setNewMaxEquity(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg border border-slate-200 font-mono text-xs"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-muted mb-1">Min Cash (0-1)</label>
                  <input
                    required
                    type="number"
                    step="0.05"
                    min="0"
                    max="1"
                    value={newMinCash}
                    onChange={(e) => setNewMinCash(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg border border-slate-200 font-mono text-xs"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-muted mb-1">Max Pos (0-1)</label>
                  <input
                    required
                    type="number"
                    step="0.05"
                    min="0.05"
                    max="1"
                    value={newMaxPos}
                    onChange={(e) => setNewMaxPos(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg border border-slate-200 font-mono text-xs"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-muted mb-1.5">
                  Restricted Tickers (Blocked by ComplianceEngine)
                </label>
                <div className="flex flex-wrap gap-1.5">
                  {ALL_TICKERS.map((t) => {
                    const active = newRestricted.includes(t);
                    return (
                      <button
                        key={t}
                        type="button"
                        onClick={() => toggleRestricted(t)}
                        className={`px-2.5 py-1 rounded-lg text-xs font-mono font-semibold border transition ${
                          active
                            ? "bg-red-50 text-red-700 border-red-300"
                            : "bg-mist text-muted border-slate-200"
                        }`}
                      >
                        {t}
                      </button>
                    );
                  })}
                </div>
              </div>

              {createErr && (
                <p className="text-xs font-mono text-red-700 bg-red-50 border border-red-200 rounded-lg p-2.5">
                  {createErr}
                </p>
              )}

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowCreate(false)}
                  className="px-4 py-2 rounded-xl text-xs font-semibold border border-slate-200 text-muted hover:bg-mist"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={busy}
                  className="px-4 py-2 rounded-xl text-xs font-semibold bg-coral text-white hover:bg-coralDark disabled:opacity-50"
                >
                  Register Mandate
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
