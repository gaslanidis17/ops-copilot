import type { AskResponse, BucketBy, DailyKpi, HeatCell, LateOrdersReport } from "./types";

async function handle<T>(response: Response): Promise<T> {
  if (!response.ok) {
    // FastAPI puts the reason in "detail"; show that instead of a bare status code.
    const body = await response.json().catch(() => ({}));
    throw new Error(typeof body.detail === "string" ? body.detail : `Request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

const getJson = <T,>(path: string, params: Record<string, string>) =>
  fetch(`${path}?${new URLSearchParams(params)}`).then((r) => handle<T>(r));

export const fetchKpis = (start: string, end: string) =>
  getJson<DailyKpi[]>("/kpis", { start, end });

export const fetchLateOrders = (city: string, start: string, end: string, by: BucketBy) =>
  getJson<LateOrdersReport>("/late-orders", { city, start, end, by });

export const fetchHeatmap = (city: string, start: string, end: string) =>
  getJson<HeatCell[]>("/heatmap", { city, start, end });

export const askQuestion = (question: string) =>
  fetch("/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  }).then((r) => handle<AskResponse>(r));
