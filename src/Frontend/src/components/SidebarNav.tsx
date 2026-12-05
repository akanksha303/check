import { Activity, ShieldCheck, Users, Play } from "lucide-react";

export type NavTab = "overview" | "clients" | "simulation" | "compliance";

interface SidebarNavProps {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  selectedClientId: string;
}

const ITEMS: Array<{ key: NavTab; label: string; icon: typeof Activity }> = [
  { key: "overview", label: "Overview & Valuation", icon: Activity },
  { key: "clients", label: "50 Client Mandates", icon: Users },
  { key: "simulation", label: "Simulation Engine", icon: Play },
  { key: "compliance", label: "Compliance & Audit", icon: ShieldCheck },
];

export function SidebarNav({ activeTab, onSelectTab, selectedClientId }: SidebarNavProps) {
  return (
    <aside className="w-64 bg-indigo-950 text-slate-100 p-5 flex flex-col justify-between shrink-0">
      <div className="space-y-6">
        <div>
          <p className="text-xs uppercase tracking-widest text-teal-300">Autonomous Mandate OS</p>
          <h1 className="text-lg font-semibold mt-1">Portfolio & Compliance</h1>
        </div>

        <nav className="space-y-1 text-sm">
          {ITEMS.map(({ key, label, icon: Icon }) => (
            <button
              key={key}
              onClick={() => onSelectTab(key)}
              className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-left transition ${
                activeTab === key ? "bg-indigo-800 text-white" : "text-slate-300 hover:bg-indigo-900"
              }`}
            >
              <Icon className="w-4 h-4" />
              {label}
            </button>
          ))}
        </nav>
      </div>

      <div className="text-xs text-slate-400 border-t border-indigo-800 pt-3">
        Active Client: <span className="text-teal-300 font-mono">{selectedClientId}</span>
      </div>
    </aside>
  );
}