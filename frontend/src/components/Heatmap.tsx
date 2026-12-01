import { useState } from "react";
import { pct } from "../stats";
import type { HeatCell } from "../types";
import { Skeleton } from "./Skeleton";

const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

// Cell colour: transparent at the lowest late rate, full red at the highest.
// The scale is relative to this city and period, so the hot spots always stand out.
function colour(rate: number, min: number, max: number) {
  const t = max > min ? (rate - min) / (max - min) : 0;
  return `rgba(239, 68, 68, ${0.08 + t * 0.85})`;
}

export function Heatmap({ cells, city, loading }: { cells: HeatCell[]; city: string; loading: boolean }) {
  const hours = [...new Set(cells.map((c) => c.hour))].sort((a, b) => a - b);
  const lookup = new Map(cells.map((c) => [`${c.weekday}-${c.hour}`, c]));
  const rates = cells.map((c) => c.late_rate);
  const [min, max] = [Math.min(...rates), Math.max(...rates)];
  // The cell under the mouse, shown in the readout line above the grid.
  const [hovered, setHovered] = useState<HeatCell | null>(null);

  return (
    <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-surface)] p-5">
      <h3 className="mb-1 text-sm font-semibold">When {city} runs late</h3>
      <p className="mb-4 text-xs text-[var(--color-text-muted)]">
        Late rate by weekday and hour the order was placed. Darker red is worse.
      </p>
      {loading ? <Skeleton className="h-56 w-full" /> : (
        <div className="overflow-x-auto">
          {/* Fixed height so the grid doesn't jump when the text appears. */}
          <p className="mb-3 h-5 text-sm">
            {hovered ? (
              <><span className="font-semibold">{DAYS[hovered.weekday]} {hovered.hour}:00</span>
                {" · "}<span style={{ color: "#ef4444" }}>{pct(hovered.late_rate)} late</span>
                <span className="text-[var(--color-text-muted)]"> of {hovered.orders} orders</span></>
            ) : (
              <span className="text-[var(--color-text-muted)]">Hover a cell to see its numbers.</span>
            )}
          </p>
          <div className="grid gap-1" onMouseLeave={() => setHovered(null)} style={{ gridTemplateColumns: `3rem repeat(${hours.length}, minmax(2.25rem, 1fr))` }}>
            <div />
            {hours.map((h) => <div key={h} className="text-center text-xs text-[var(--color-text-muted)]">{h}:00</div>)}
            {DAYS.map((day, weekday) => [
              <div key={day} className="flex items-center text-xs text-[var(--color-text-muted)]">{day}</div>,
              ...hours.map((h) => {
                const cell = lookup.get(`${weekday}-${h}`);
                return (
                  <div key={`${day}-${h}`} onMouseEnter={() => setHovered(cell ?? null)}
                    className="flex h-8 cursor-default items-center justify-center rounded text-[10px] tabular-nums hover:ring-2 hover:ring-white/60"
                    style={{ backgroundColor: cell ? colour(cell.late_rate, min, max) : "transparent" }}
                  >
                    {cell ? Math.round(cell.late_rate * 100) : ""}
                  </div>
                );
              }),
            ])}
          </div>
        </div>
      )}
    </div>
  );
}
