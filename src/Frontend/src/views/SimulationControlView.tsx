import { SimulationSummary } from "../types/api";

interface SimulationControlViewProps {
  simSummary: SimulationSummary | null;
  busy: boolean;
  onRunBatch: (maxSteps?: number) => void;
}

export function SimulationControlView({ simSummary, busy, onRunBatch }: SimulationControlViewProps) {
  return (
    <section className="bg-white border border-slate-200 rounded-xl p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold">Two-Year Virtual Clock & Multi-Agent Runner</h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Executes LangGraph market, portfolio, risk, and deterministic compliance/execution per account.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            disabled={busy}
            onClick={() => onRunBatch(10)}
            className="px-3 py-2 rounded-lg text-sm font-medium border border-slate-300 hover:bg-slate-50 disabled:opacity-50"
          >
            Step 10 Days
          </button>
          <button
            disabled={busy}
            onClick={() => onRunBatch()}
            className="px-3.5 py-2 rounded-lg text-sm font-medium bg-indigo-900 text-white hover:bg-indigo-950 disabled:opacity-50"
          >
            Run Remaining Days
          </button>
        </div>
      </div>

      {simSummary ? (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 pt-2 text-sm">
          <div>
            <p className="text-xs text-slate-500">Simulation ID</p>
            <p className="font-mono font-medium mt-0.5">{simSummary.simulation_id}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">Status</p>
            <p className="font-mono font-medium mt-0.5">{simSummary.status}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">Days Processed</p>
            <p className="font-mono font-medium mt-0.5">
              {simSummary.trading_days_processed} / {simSummary.total_trading_days}
            </p>
          </div>
          <div>
            <p className="text-xs text-slate-500">Avg Final NAV</p>
            <p className="font-mono font-medium mt-0.5">
              ${Number(simSummary.average_final_nav).toLocaleString()}
            </p>
          </div>
        </div>
      ) : (
        <p className="text-sm text-slate-500">Click a step or run action to advance the simulation clock.</p>
      )}
    </section>
  );
}