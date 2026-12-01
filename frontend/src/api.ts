import type { BucketBy, DailyKpi, LateOrdersReport } from "./types";

async function getJson<T>(path: string, params: Record<string, string>): Promise<T> {
  const response = await fetch(`${path}?${new URLSearchParams(params)}`);
  if (!response.ok) {
    // FastAPI puts the reason in "detail"; show that instead of a bare status code.
    const body = await response.json().catch(() => ({}));
    throw new Error(typeof body.detail === "string" ? body.detail : `Request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

export const fetchKpis = (start: string, end: string) =>
  getJson<DailyKpi[]>("/kpis", { start, end });

export const fetchLateOrders = (city: string, start: string, end: string, by: BucketBy) =>
  getJson<LateOrdersReport>("/late-orders", { city, start, end, by });
