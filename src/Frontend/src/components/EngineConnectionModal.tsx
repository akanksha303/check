import { useState } from "react";
import { Server, X, CheckCircle2 } from "lucide-react";
import { getApiBaseUrl, setCustomApiBaseUrl } from "../services/apiClient";

interface EngineConnectionModalProps {
  open: boolean;
  onClose: () => void;
  onSaved: () => void;
}

export function EngineConnectionModal({ open, onClose, onSaved }: EngineConnectionModalProps) {
  const [urlInput, setUrlInput] = useState(getApiBaseUrl());

  if (!open) return null;

  function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setCustomApiBaseUrl(urlInput);
    onSaved();
    onClose();
  }

  function handleClear() {
    setCustomApiBaseUrl("");
    setUrlInput(getApiBaseUrl());
    onSaved();
    onClose();
  }

  return (
    <div className="fixed inset-0 z-50 bg-ink/40 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl border border-slate-200 max-w-md w-full p-6 space-y-4 shadow-xl">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Server className="w-4 h-4 text-coral" />
            <h3 className="text-base font-bold text-ink">Render / Backend API Endpoint</h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-mist text-muted"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <p className="text-xs text-muted leading-relaxed">
          Point this Vercel UI to your deployed Render FastAPI service URL (e.g.{" "}
          <code className="bg-mist px-1.5 py-0.5 rounded">https://your-service.onrender.com</code>) or{" "}
          <code className="bg-mist px-1.5 py-0.5 rounded">/api</code> for local Vite proxy.
        </p>

        <form onSubmit={handleSave} className="space-y-3">
          <input
            type="text"
            value={urlInput}
            onChange={(e) => setUrlInput(e.target.value)}
            placeholder="https://your-render-backend.onrender.com"
            className="w-full px-3 py-2.5 rounded-xl border border-slate-200 font-mono text-xs focus:outline-none focus:border-coral"
          />

          <div className="flex items-center justify-between gap-2 pt-1">
            <button
              type="button"
              onClick={handleClear}
              className="px-3 py-2 rounded-xl text-xs font-semibold text-muted hover:bg-mist"
            >
              Reset to Env Default
            </button>
            <button
              type="submit"
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-semibold bg-coral text-white hover:bg-coralDark"
            >
              <CheckCircle2 className="w-3.5 h-3.5" /> Save &amp; Connect
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
