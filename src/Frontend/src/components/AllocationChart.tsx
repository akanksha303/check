import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Legend,
  CartesianGrid,
} from "recharts";
import { AllocationItem } from "../types/api";

interface Props {
  allocations: AllocationItem[];
}

export function AllocationChart({ allocations }: Props) {
  const chartData = allocations.map((item) => ({
    ticker: item.ticker,
    actualPct: Number((parseFloat(item.weight) * 100).toFixed(2)),
    targetPct:
      item.target_weight !== null ? Number((parseFloat(item.target_weight) * 100).toFixed(2)) : 0,
    marketValue: parseFloat(item.market_value),
  }));

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={chartData} margin={{ top: 10, right: 16, left: 0, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
          <XAxis dataKey="ticker" tick={{ fontSize: 12, fill: "#475569" }} />
          <YAxis unit="%" tick={{ fontSize: 12, fill: "#475569" }} />
          <Tooltip
            contentStyle={{
              borderRadius: "12px",
              border: "1px solid #E2E8F0",
              fontSize: "12px",
            }}
            formatter={(val: number, name: string) => [`${val.toFixed(2)}%`, name]}
          />
          <Legend wrapperStyle={{ fontSize: "12px" }} />
          <Bar dataKey="actualPct" name="Actual Weight %" fill="#0B1221" radius={[6, 6, 0, 0]} />
          <Bar dataKey="targetPct" name="Policy Target %" fill="#EE5A3B" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
