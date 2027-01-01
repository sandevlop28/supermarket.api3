import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
export default function SalesChart({ week, cash }) {
  return (
    <ResponsiveContainer width="100%" height="100%">
      <AreaChart
        data={week}
        margin={{ left: 0, right: 18, top: 20, bottom: 0 }}
      >
        <defs>
          <linearGradient id="fill" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0%" stopColor="#158468" stopOpacity=".32" />
            <stop offset="100%" stopColor="#158468" stopOpacity=".02" />
          </linearGradient>
        </defs>
        <CartesianGrid vertical={false} strokeDasharray="4 5" />
        <XAxis dataKey="day" tickLine={false} axisLine={false} />
        <YAxis
          width={64}
          tickFormatter={(v) =>
            "₹" + v.toLocaleString("en-IN", { notation: "compact" })
          }
          axisLine={false}
          tickLine={false}
        />
        <Tooltip formatter={(v) => [cash(v), "Sales"]} />
        <Area
          type="monotone"
          dataKey="total"
          stroke="#0c7d60"
          strokeWidth={3}
          fill="url(#fill)"
          dot={{ r: 3 }}
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}
