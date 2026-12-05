import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import { PerformanceSnapshot } from "../types/api";

interface NavHistoryChartProps {
  history: PerformanceSnapshot[];
  initialCash: number;
}

export function NavHistoryChart({ history, initialCash }: NavHistoryChartProps) {
  if (history.length === 0) {
    return (
      <div className="h-72 flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 bg-mist/50 text-center p-6">
        <p className="text-sm font-semibold text-ink">No simulated trading days yet</p>
        <p className="text-xs text-muted mt-1">
          Click <span className="font-semibold text-coral">Step 30d</span> or{" "}
          <span className="font-semibold text-ink">Run 504d</span> above to plot the 2-year NAV curve.
        </p>
      </div>
    );
  }

  const data = history.map((pt) => ({
    date: pt.as_of_date,
    nav: Number(parseFloat(pt.total_nav).toFixed(2)),
    drawdownPct: Number((parseFloat(pt.max_drawdown) * 100).toFixed(2)),
    returnPct: Number((parseFloat(pt.cumulative_return) * 100).toFixed(2)),
  }));

  const minNav = Math.min(initialCash * 0.95, ...data.map((d) => d.nav));
  const maxNav = Math.max(initialCash * 1.05, ...data.map((d) => d.nav));

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 10, right: 16, left: 6, bottom: 8 }}>
          <defs>
            <linearGradient id="navFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#EE5A3B" stopOpacity={0.25} />
              <stop offset="95%" stopColor="#EE5A3B" stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
          <XAxis
            dataKey="date"
            tick={{ fontSize: 11, fill: "#64748B" }}
            minTickGap={32}
          />
          <YAxis
            domain={[Math.floor(minNav * 0.99), Math.ceil(maxNav * 1.01)]}
            tick={{ fontSize: 11, fill: "#64748B" }}
            tickFormatter={(v: number) => `$${(v / 1000).toFixed(0)}k`}
          />
          <Tooltip
            contentStyle={{
              borderRadius: "12px",
              border: "1px solid #E2E8F0",
              fontSize: "12px",
            }}
            formatter={(val: number, name: string) => {
              if (name === "NAV") return [`$${val.toLocaleString()}`, "Portfolio NAV"];
              return [`${val.toFixed(2)}%`, name];
            }}
          />
          <Area
            type="monotone"
            dataKey="nav"
            name="NAV"
            stroke="#EE5A3B"
            strokeWidth={2.2}
            fill="url(#navFill)"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
