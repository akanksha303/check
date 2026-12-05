import { Play, Pause, RotateCcw } from "lucide-react";

interface SimulationBarProps {
  clients: Array<{ client_id: string; risk_profile: string }>;
  selectedClientId: string;
  onSelectClient: (clientId: string) => void;
  onStepBatch: (maxSteps?: number) => void;
  onPause: () => void;
  canPause: boolean;
  busy: boolean;
}

export function SimulationBar({
  clients,
  selectedClientId,
  onSelectClient,
  onStepBatch,
  onPause,
  canPause,
  busy,
}: SimulationBarProps) {
  return (
    <header className="flex flex-wrap items-center justify-between gap-4 bg-white border border-slate-200 rounded-xl p-4">
      <div className="flex items-center gap-3">
        <label className="text-sm font-medium text-slate-600">Inspect Account:</label>
        <select
          value={selectedClientId}
          onChange={(e) => onSelectClient(e.target.value)}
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
          onClick={() => onStepBatch(30)}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-sm font-medium bg-teal-700 text-white hover:bg-teal-800 disabled:opacity-50"
        >
          <Play className="w-4 h-4" /> Step 30 Days
        </button>
        <button
          disabled={busy}
          onClick={() => onStepBatch()}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-sm font-medium bg-indigo-900 text-white hover:bg-indigo-950 disabled:opacity-50"
        >
          <RotateCcw className="w-4 h-4" /> Run Full Horizon
        </button>
        {canPause && (
          <button
            disabled={busy}
            onClick={onPause}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium border border-slate-300 hover:bg-slate-100"
          >
            <Pause className="w-4 h-4" /> Pause
          </button>
        )}
      </div>
    </header>
  );
}