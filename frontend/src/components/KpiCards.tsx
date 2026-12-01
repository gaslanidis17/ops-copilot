import type { ReactNode } from "react";
import { AlertTriangle, Clock, Package, Users } from "lucide-react";
import type { DailyKpi } from "../types";

interface CardProps {
  title: string;
  value: string;
  subtitle: string;
  icon: ReactNode;
  color: string;
}

function Card({ title, value, subtitle, icon, color }: CardProps) {
  return (
    <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-surface)] p-5">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-[var(--color-text-muted)]">{title}</p>
          <p className="mt-1 text-2xl font-bold" style={{ color }}>{value}</p>
          <p className="mt-1 text-xs text-[var(--color-text-muted)]">{subtitle}</p>
        </div>
        {/* "18" appended to a hex colour = the same colour at ~10% opacity */}
        <div className="flex h-10 w-10 items-center justify-center rounded-lg" style={{ backgroundColor: `${color}18` }}>
          {icon}
        </div>
      </div>
    </div>
  );
}

const pct = (x: number) => `${(x * 100).toFixed(1)}%`;

export function KpiCards({ rows }: { rows: DailyKpi[] }) {
  // The API returns one row per city per day. For the headline numbers each
  // row is weighted by its order count, so busy days count for more.
  const orders = rows.reduce((sum, r) => sum + r.orders, 0);
  const weighted = (field: "late_rate" | "second_courier_rate" | "avg_delivery_minutes") =>
    orders ? rows.reduce((sum, r) => sum + r[field] * r.orders, 0) / orders : 0;

  return (
    <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      <Card title="Orders" value={orders.toLocaleString()} subtitle="all cities in the period"
        icon={<Package size={20} color="#3b82f6" />} color="#3b82f6" />
      <Card title="Late rate" value={pct(weighted("late_rate"))} subtitle="delivered after the promised time"
        icon={<AlertTriangle size={20} color="#ef4444" />} color="#ef4444" />
      <Card title="Avg delivery" value={`${weighted("avg_delivery_minutes").toFixed(1)} min`} subtitle="all orders"
        icon={<Clock size={20} color="#f59e0b" />} color="#f59e0b" />
      <Card title="Second courier" value={pct(weighted("second_courier_rate"))} subtitle="orders that needed two couriers"
        icon={<Users size={20} color="#10b981" />} color="#10b981" />
    </div>
  );
}
