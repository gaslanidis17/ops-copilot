import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { DailyKpi } from "../types";

const COLORS = ["#3b82f6", "#ef4444", "#10b981", "#f59e0b", "#a855f7"];

export function LateRateTrend({ rows, cities }: { rows: DailyKpi[]; cities: string[] }) {
  // Recharts wants one object per x value: { day, Northport: 0.1, Eastvale: 0.2, ... }
  const byDay = new Map<string, Record<string, number | string>>();
  for (const r of rows) {
    const point = byDay.get(r.day) ?? { day: r.day.slice(5) };
    point[r.city] = Math.round(r.late_rate * 1000) / 10;
    byDay.set(r.day, point);
  }
  const data = [...byDay.values()];

  return (
    <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-surface)] p-5">
      <h3 className="mb-1 text-sm font-semibold">Late rate by day</h3>
      <p className="mb-4 text-xs text-[var(--color-text-muted)]">% of orders delivered after the promised time, per city</p>
      <div className="h-72">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <CartesianGrid stroke="#2a2e3d" strokeDasharray="3 3" />
            <XAxis dataKey="day" stroke="#94a3b8" fontSize={12} />
            <YAxis stroke="#94a3b8" fontSize={12} unit="%" />
            <Tooltip contentStyle={{ background: "#1e2130", border: "1px solid #2a2e3d" }} />
            <Legend />
            {cities.map((city, i) => (
              <Line key={city} type="monotone" dataKey={city} stroke={COLORS[i % COLORS.length]} strokeWidth={2} dot={false} />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
