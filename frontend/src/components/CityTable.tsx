import { RED, byCity, pct, type Summary } from "../stats";
import type { DailyKpi } from "../types";
import { Skeleton } from "./Skeleton";

type Field = "late_rate" | "avg_delivery_minutes" | "second_courier_rate";

const COLUMNS: { field: Field; label: string; format: (x: number) => string }[] = [
  { field: "late_rate", label: "Late rate", format: pct },
  { field: "avg_delivery_minutes", label: "Avg delivery", format: (x) => `${x.toFixed(1)} min` },
  { field: "second_courier_rate", label: "Second courier", format: pct },
];

export function CityTable({ rows, previous, loading }: { rows: DailyKpi[]; previous: DailyKpi[]; loading: boolean }) {
  const now = [...byCity(rows)].sort(([, a], [, b]) => b.late_rate - a.late_rate);
  const before = byCity(previous);
  // For each column, the highest value is the worst one; that cell goes red.
  const worst = (field: Field) => Math.max(...now.map(([, s]) => s[field]));

  const change = (city: string, s: Summary) => {
    const b = before.get(city);
    if (!b) return <span className="text-[var(--color-text-muted)]">–</span>;
    const d = (s.late_rate - b.late_rate) * 100;
    return <span style={{ color: d > 0 ? RED : "#10b981" }}>{d > 0 ? "+" : ""}{d.toFixed(1)} pts</span>;
  };

  return (
    <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-surface)] p-5">
      <h3 className="mb-1 text-sm font-semibold">Cities side by side</h3>
      <p className="mb-4 text-xs text-[var(--color-text-muted)]">Sorted by late rate. The worst value in each column is red.</p>
      {loading ? <Skeleton className="h-48 w-full" /> : (
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-[var(--color-border)] text-left text-xs text-[var(--color-text-muted)]">
              <th className="py-2 font-medium">City</th>
              <th className="py-2 text-right font-medium">Orders</th>
              {COLUMNS.map((c) => <th key={c.field} className="py-2 text-right font-medium">{c.label}</th>)}
              <th className="py-2 text-right font-medium">Late rate change</th>
            </tr>
          </thead>
          <tbody>
            {now.map(([city, s]) => (
              <tr key={city} className="border-b border-[var(--color-border)] last:border-0">
                <td className="py-2.5 font-medium">{city}</td>
                <td className="py-2.5 text-right tabular-nums">{s.orders.toLocaleString()}</td>
                {COLUMNS.map((c) => {
                  const isWorst = s[c.field] === worst(c.field);
                  return (
                    <td key={c.field} className="py-2.5 text-right tabular-nums"
                      style={isWorst ? { color: RED, fontWeight: 600 } : undefined}>
                      {c.format(s[c.field])}
                    </td>
                  );
                })}
                <td className="py-2.5 text-right tabular-nums">{change(city, s)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
