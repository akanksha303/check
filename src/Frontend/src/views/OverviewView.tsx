import { PortfolioValuation, ComplianceSummary } from "../types/api";
import { AllocationChart } from "../components/AllocationChart";

interface OverviewViewProps {
  valuation: PortfolioValuation | null;
  compliance: ComplianceSummary | null;
}

export function OverviewView({ valuation, compliance }: OverviewViewProps) {
  return (
    <div className="space-y-6">
      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <p className="text-xs text-slate-500">Client Total NAV</p>
          <p className="text-2xl font-semibold mt-1 font-mono">
            ${valuation ? Number(valuation.total_nav).toLocaleString() : "—"}
          </p>
        </div>
        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <p className="text-xs text-slate-500">Cumulative Return</p>
          <p className="text-2xl font-semibold mt-1 font-mono text-teal-700">
            {valuation ? `${(parseFloat(valuation.cumulative_return) * 100).toFixed(2)}%` : "—"}
          </p>
        </div>
        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <p className="text-xs text-slate-500">Executed / Rejected Orders</p>
          <p className="text-2xl font-semibold mt-1 font-mono">
            {compliance ? `${compliance.total_orders_executed} / ${compliance.total_orders_rejected}` : "0 / 0"}
          </p>
        </div>
        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <p className="text-xs text-slate-500">Executed Compliance Violations</p>
          <p className="text-2xl font-semibold mt-1 font-mono text-indigo-900">
            {compliance ? compliance.executed_compliance_violations : 0}
          </p>
        </div>
      </section>

      {valuation && (
        <section className="bg-white border border-slate-200 rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold">Allocation Breakdown ({valuation.as_of_date})</h2>
            <span className="text-xs font-mono text-slate-500">
              Cash: {(parseFloat(valuation.cash_weight) * 100).toFixed(2)}% | Equity:{" "}
              {(parseFloat(valuation.equity_weight) * 100).toFixed(2)}%
            </span>
          </div>
          <AllocationChart allocations={valuation.allocations} />
        </section>
      )}
    </div>
  );
}