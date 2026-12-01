import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { RED, worstCity } from "../stats";
import type { DailyKpi } from "../types";
import { Skeleton } from "./Skeleton";

// Calm colours for every city except the worst one, which is red and thicker.
const CALM = ["#3b82f6", "#64748b", "#10b981", "#a855f7", "#0ea5e9"];

export function LateRateTrend({ rows, cities, loading }: { rows: DailyKpi[]; cities: string[]; loading: boolean }) {
  // Recharts wants one object per x value: { day, Northport: 10.2, Eastvale: 21.5, ... }
  const byDay = new Map<string, Record<string, number | string>>();
  for (const r of rows) {
    const point = byDay.get(r.day) ?? { day: r.day.slice(5) };
    point[r.city] = Math.round(r.late_rate * 1000) / 10;
    byDay.set(r.day, point);
  }
  const data = [...byDay.values()];
  const worst = worstCity(rows);
  const calm = cities.filter((c) => c !== worst);

  return (
    <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-surface)] p-5">
      <h3 className="mb-1 text-sm font-semibold">Late rate by day</h3>
      <p className="mb-4 text-xs text-[var(--color-text-muted)]">
        % of orders delivered after the promised time.{worst && <> <span style={{ color: RED }}>{worst}</span> is the worst city in this period.</>}
      </p>
      <div className="h-72">
        {loading ? <Skeleton className="h-full w-full" /> : (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data}>
              <CartesianGrid stroke="#2a2e3d" strokeDasharray="3 3" />
              <XAxis dataKey="day" stroke="#94a3b8" fontSize={12} />
              <YAxis stroke="#94a3b8" fontSize={12} unit="%" />
              <Tooltip contentStyle={{ background: "#1e2130", border: "1px solid #2a2e3d" }} />
              <Legend />
              {cities.map((city) => city === worst ? (
                <Line key={city} type="monotone" dataKey={city} stroke={RED} strokeWidth={3} dot={false} />
              ) : (
                <Line key={city} type="monotone" dataKey={city} stroke={CALM[calm.indexOf(city) % CALM.length]}
                  strokeWidth={1.5} strokeOpacity={0.7} dot={false} />
              ))}
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}
