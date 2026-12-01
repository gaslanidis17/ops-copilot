import { useEffect, useMemo, useState } from "react";
import { Activity } from "lucide-react";
import { fetchKpis, fetchLateOrders } from "./api";
import { AskPanel } from "./components/AskPanel";
import { KpiCards } from "./components/KpiCards";
import { LateRateTrend } from "./components/LateRateTrend";
import { LatenessBreakdown } from "./components/LatenessBreakdown";
import type { BucketBy, DailyKpi, LateOrdersReport } from "./types";

const input = "rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-1.5 text-sm";

export default function App() {
  const [start, setStart] = useState("2026-11-01");
  const [end, setEnd] = useState("2026-11-30");
  const [kpis, setKpis] = useState<DailyKpi[]>([]);
  const [city, setCity] = useState("Eastvale");
  const [by, setBy] = useState<BucketBy>("hour");
  const [report, setReport] = useState<LateOrdersReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Reload the KPIs whenever the date range changes.
  useEffect(() => {
    fetchKpis(start, end).then(setKpis).then(() => setError(null)).catch((e) => setError(e.message));
  }, [start, end]);

  // Reload the breakdown whenever the city, grouping or dates change.
  useEffect(() => {
    fetchLateOrders(city, start, end, by).then(setReport).catch((e) => setError(e.message));
  }, [city, start, end, by]);

  const cities = useMemo(() => [...new Set(kpis.map((r) => r.city))].sort(), [kpis]);

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-50 border-b border-[var(--color-border)] bg-[var(--color-bg)]/80 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#3b82f618]">
              <Activity size={20} color="#3b82f6" />
            </div>
            <div>
              <h1 className="text-lg font-semibold">Ops Copilot</h1>
              <p className="text-xs text-[var(--color-text-muted)]">Delivery operations · synthetic data</p>
            </div>
          </div>
          <div className="flex items-center gap-2 text-sm">
            <input type="date" className={input} value={start} onChange={(e) => setStart(e.target.value)} />
            <span className="text-[var(--color-text-muted)]">to</span>
            <input type="date" className={input} value={end} onChange={(e) => setEnd(e.target.value)} />
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-6 py-6">
        {error && (
          <div className="rounded-lg border border-[#ef444455] bg-[#ef444418] px-4 py-3 text-sm">
            {error}. Is the API running on port 8000?
          </div>
        )}
        <AskPanel />
        <KpiCards rows={kpis} />
        <LateRateTrend rows={kpis} cities={cities} />
        <LatenessBreakdown report={report} cities={cities.length ? cities : [city]} city={city} by={by} onCity={setCity} onBy={setBy} />
      </main>
    </div>
  );
}
