import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from "recharts";
import { AllocationItem } from "../types/api";

interface Props {
  allocations: AllocationItem[];
}

const PALETTE = ["#312e81", "#0f766e", "#c2410c", "#4338ca", "#0d9488", "#d97706"];

export function AllocationChart({ allocations }: Props) {
  const chartData = allocations.map((item) => ({
    ticker: item.ticker,
    weightPct: Number((parseFloat(item.weight) * 100).toFixed(2)),
    marketValue: parseFloat(item.market_value),
  }));

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={chartData} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
          <XAxis dataKey="ticker" tick={{ fontSize: 12 }} />
          <YAxis unit="%" tick={{ fontSize: 12 }} />
          <Tooltip
            formatter={(val: number) => [`${val.toFixed(2)}%`, "Portfolio Weight"]}
          />
          <Bar dataKey="weightPct" radius={[6, 6, 0, 0]}>
            {chartData.map((_, idx) => (
              <Cell key={idx} fill={PALETTE[idx % PALETTE.length]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}