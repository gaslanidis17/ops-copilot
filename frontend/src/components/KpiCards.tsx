import type { ReactNode } from "react";
import { AlertTriangle, ArrowDownRight, ArrowUpRight, Clock, Package, Users } from "lucide-react";
import { GREEN, RED, pct, summarize, type Summary } from "../stats";
import type { DailyKpi } from "../types";
import { Skeleton } from "./Skeleton";

interface CardProps {
  title: string;
  value: string;
  icon: ReactNode;
  color: string;
  delta: number | null;     // change against the previous period
  deltaLabel: string;       // the same change, formatted
  higherIsBad: boolean;     // a rising late rate is bad, rising orders is good
  loading: boolean;
}

function Card({ title, value, icon, color, delta, deltaLabel, higherIsBad, loading }: CardProps) {
  const bad = delta !== null && (higherIsBad ? delta > 0 : delta < 0);
  const Arrow = delta !== null && delta < 0 ? ArrowDownRight : ArrowUpRight;
  return (
    <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-surface)] p-5">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-[var(--color-text-muted)]">{title}</p>
          {loading ? <Skeleton className="mt-2 h-7 w-24" /> : (
            <p className="mt-1 text-2xl font-bold" style={{ color }}>{value}</p>
          )}
          {!loading && delta !== null && delta !== 0 && (
            <p className="mt-1 flex items-center gap-1 text-xs" style={{ color: bad ? RED : GREEN }}>
              <Arrow size={14} /> {deltaLabel}
              <span className="text-[var(--color-text-muted)]">vs previous period</span>
            </p>
          )}
        </div>
        {/* "18" appended to a hex colour = the same colour at ~10% opacity */}
        <div className="flex h-10 w-10 items-center justify-center rounded-lg" style={{ backgroundColor: `${color}18` }}>
          {icon}
        </div>
      </div>
    </div>
  );
}

const sign = (x: number) => (x > 0 ? "+" : "");

export function KpiCards({ rows, previous, loading }: { rows: DailyKpi[]; previous: DailyKpi[]; loading: boolean }) {
  const now = summarize(rows);
  // No data for the previous window (e.g. the first week) means no arrows.
  const before: Summary | null = previous.length ? summarize(previous) : null;

  // Rates change in percentage points ("+2.1 pts"), not percent of a percent.
  const points = (field: "late_rate" | "second_courier_rate") => {
    const d = before ? now[field] - before[field] : null;
    return { delta: d, deltaLabel: d === null ? "" : `${sign(d)}${(d * 100).toFixed(1)} pts` };
  };
  const ordersDelta = before && before.orders ? (now.orders - before.orders) / before.orders : null;
  const minutesDelta = before ? now.avg_delivery_minutes - before.avg_delivery_minutes : null;

  return (
    <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      <Card title="Orders" value={now.orders.toLocaleString()} loading={loading}
        delta={ordersDelta} deltaLabel={ordersDelta === null ? "" : `${sign(ordersDelta)}${(ordersDelta * 100).toFixed(1)}%`}
        higherIsBad={false} icon={<Package size={20} color="#3b82f6" />} color="#3b82f6" />
      <Card title="Late rate" value={pct(now.late_rate)} loading={loading} {...points("late_rate")}
        higherIsBad icon={<AlertTriangle size={20} color={RED} />} color={RED} />
      <Card title="Avg delivery" value={`${now.avg_delivery_minutes.toFixed(1)} min`} loading={loading}
        delta={minutesDelta} deltaLabel={minutesDelta === null ? "" : `${sign(minutesDelta)}${minutesDelta.toFixed(1)} min`}
        higherIsBad icon={<Clock size={20} color="#f59e0b" />} color="#f59e0b" />
      <Card title="Second courier" value={pct(now.second_courier_rate)} loading={loading} {...points("second_courier_rate")}
        higherIsBad icon={<Users size={20} color={GREEN} />} color={GREEN} />
    </div>
  );
}
