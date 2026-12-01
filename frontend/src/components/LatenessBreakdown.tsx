import { Bar, BarChart, CartesianGrid, Cell, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { BucketBy, LateOrdersReport } from "../types";

interface Props {
  report: LateOrdersReport | null;
  cities: string[];
  city: string;
  by: BucketBy;
  onCity: (city: string) => void;
  onBy: (by: BucketBy) => void;
}

const select = "rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] px-3 py-1.5 text-sm";

export function LatenessBreakdown({ report, cities, city, by, onCity, onBy }: Props) {
  const worst = report ? [...report.buckets].sort((a, b) => b.lift - a.lift)[0] : null;

  return (
    <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-surface)] p-5">
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="mb-1 text-sm font-semibold">Where late orders come from</h3>
          <p className="text-xs text-[var(--color-text-muted)]">
            Lift = bucket late rate ÷ city late rate. Above 1 (red) is worse than the city's normal.
          </p>
        </div>
        <div className="flex gap-2">
          <select className={select} value={city} onChange={(e) => onCity(e.target.value)}>
            {cities.map((c) => <option key={c}>{c}</option>)}
          </select>
          <select className={select} value={by} onChange={(e) => onBy(e.target.value as BucketBy)}>
            <option value="hour">by hour</option>
            <option value="weight">by weight</option>
            <option value="couriers">by couriers</option>
          </select>
        </div>
      </div>

      {worst && (
        <p className="mb-4 rounded-lg bg-[#ef444418] px-3 py-2 text-sm">
          Worst bucket in {report!.city}: <b>{worst.bucket}</b>, late {(worst.late_rate * 100).toFixed(0)}% of the time,{" "}
          <b>{worst.lift}×</b> the city's normal.
        </p>
      )}

      <div className="h-72">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={report?.buckets ?? []}>
            <CartesianGrid stroke="#2a2e3d" strokeDasharray="3 3" />
            <XAxis dataKey="bucket" stroke="#94a3b8" fontSize={12} />
            <YAxis stroke="#94a3b8" fontSize={12} />
            <Tooltip contentStyle={{ background: "#1e2130", border: "1px solid #2a2e3d" }} cursor={{ fill: "#ffffff08" }} />
            <ReferenceLine y={1} stroke="#94a3b8" strokeDasharray="4 4" />
            <Bar dataKey="lift" radius={[4, 4, 0, 0]}>
              {(report?.buckets ?? []).map((b) => (
                <Cell key={b.bucket} fill={b.lift > 1 ? "#ef4444" : "#3b82f6"} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
