import { ClientSummary } from "../types/api";

interface ClientsAndPolicyViewProps {
  clients: ClientSummary[];
  selectedClientId: string;
  onSelectClient: (clientId: string) => void;
}

export function ClientsAndPolicyView({
  clients,
  selectedClientId,
  onSelectClient,
}: ClientsAndPolicyViewProps) {
  return (
    <section className="bg-white border border-slate-200 rounded-xl overflow-hidden">
      <div className="px-4 py-3 border-b border-slate-200 flex items-center justify-between">
        <h2 className="text-base font-semibold">Client Mandates & Policy Bounds</h2>
        <span className="text-xs font-mono text-slate-500">{clients.length} accounts</span>
      </div>
      <table className="w-full text-sm text-left">
        <thead className="bg-slate-100 text-slate-600 text-xs uppercase">
          <tr>
            <th className="px-4 py-3">Client</th>
            <th className="px-4 py-3">Profile</th>
            <th className="px-4 py-3">Cash Balance</th>
            <th className="px-4 py-3">Max Equity</th>
            <th className="px-4 py-3">Min Cash</th>
            <th className="px-4 py-3">Restricted</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-200">
          {clients.map((c) => {
            const active = c.client_id === selectedClientId;
            return (
              <tr
                key={c.client_id}
                onClick={() => onSelectClient(c.client_id)}
                className={`cursor-pointer ${active ? "bg-indigo-50/60" : "hover:bg-slate-50"}`}
              >
                <td className="px-4 py-2.5 font-mono font-medium">{c.client_id}</td>
                <td className="px-4 py-2.5 capitalize">{c.risk_profile}</td>
                <td className="px-4 py-2.5 font-mono">${Number(c.cash_balance).toLocaleString()}</td>
                <td className="px-4 py-2.5 font-mono">{(parseFloat(c.max_equity_weight) * 100).toFixed(0)}%</td>
                <td className="px-4 py-2.5 font-mono">{(parseFloat(c.min_cash_weight) * 100).toFixed(0)}%</td>
                <td className="px-4 py-2.5 font-mono text-xs text-amber-800">
                  {c.restricted_tickers.join(", ") || "None"}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </section>
  );
}