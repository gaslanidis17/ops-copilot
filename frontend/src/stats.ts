import type { DailyKpi } from "./types";

export interface Summary {
  orders: number;
  late_rate: number;
  avg_delivery_minutes: number;
  second_courier_rate: number;
}

// The API returns one row per city per day. To combine rows, each one is
// weighted by its order count, so a busy day counts for more than a quiet one.
export function summarize(rows: DailyKpi[]): Summary {
  const orders = rows.reduce((sum, r) => sum + r.orders, 0);
  const weighted = (field: keyof Omit<Summary, "orders">) =>
    orders ? rows.reduce((sum, r) => sum + r[field] * r.orders, 0) / orders : 0;
  return {
    orders,
    late_rate: weighted("late_rate"),
    avg_delivery_minutes: weighted("avg_delivery_minutes"),
    second_courier_rate: weighted("second_courier_rate"),
  };
}

export function byCity(rows: DailyKpi[]): Map<string, Summary> {
  const groups = new Map<string, DailyKpi[]>();
  for (const r of rows) groups.set(r.city, [...(groups.get(r.city) ?? []), r]);
  return new Map([...groups].map(([city, cityRows]) => [city, summarize(cityRows)]));
}

// The city with the highest late rate. Used to colour it red everywhere.
export function worstCity(rows: DailyKpi[]): string | null {
  let worst: string | null = null;
  let highest = -1;
  for (const [city, s] of byCity(rows)) {
    if (s.late_rate > highest) [worst, highest] = [city, s.late_rate];
  }
  return worst;
}

// The window of the same length that ends the day before `start`.
// 24-30 Nov (7 days) -> 17-23 Nov.
const DAY = 86_400_000;
const toDate = (s: string) => new Date(`${s}T00:00:00Z`);
const toIso = (d: Date) => d.toISOString().slice(0, 10);

export function previousWindow(start: string, end: string): [string, string] {
  const days = (toDate(end).getTime() - toDate(start).getTime()) / DAY + 1;
  const prevEnd = new Date(toDate(start).getTime() - DAY);
  const prevStart = new Date(prevEnd.getTime() - (days - 1) * DAY);
  return [toIso(prevStart), toIso(prevEnd)];
}

export const pct = (x: number) => `${(x * 100).toFixed(1)}%`;

export const RED = "#ef4444";
export const GREEN = "#10b981";
