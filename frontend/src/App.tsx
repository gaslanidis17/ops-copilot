import { useEffect, useMemo, useState } from "react";
import { fetchHeatmap, fetchKpis, fetchLateOrders } from "./api";
import { AskPanel } from "./components/AskPanel";
import { CityTable } from "./components/CityTable";
import { Heatmap } from "./components/Heatmap";
import { KpiCards } from "./components/KpiCards";
import { LateRateTrend } from "./components/LateRateTrend";
import { LatenessBreakdown } from "./components/LatenessBreakdown";
import { previousWindow } from "./stats";
import type { BucketBy, DailyKpi, HeatCell, LateOrdersReport } from "./types";

// "2026-11-24", "2026-11-30" -> "24 Nov → 30 Nov 2026"
function prettyRange(start: string, end: string) {
  const fmt = (iso: string, withYear: boolean) =>
    new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", {
      day: "numeric", month: "short", timeZone: "UTC", ...(withYear ? { year: "numeric" } : {}),
    });
  return `${fmt(start, false)} → ${fmt(end, true)}`;
}

const input = "rounded-lg border border-[var(--color-border)] bg-[var(--color-bg)] px-3 py-1.5 text-sm";

export default function App() {
  // Default view: the last 7 days of data, compared with the 7 days before.
  const [start, setStart] = useState("2026-11-24");
  const [end, setEnd] = useState("2026-11-30");
  const [kpis, setKpis] = useState<DailyKpi[]>([]);
  const [previous, setPrevious] = useState<DailyKpi[]>([]);
  const [kpisLoading, setKpisLoading] = useState(true);
  const [city, setCity] = useState("Eastvale");
  const [by, setBy] = useState<BucketBy>("hour");
  const [report, setReport] = useState<LateOrdersReport | null>(null);
  const [heat, setHeat] = useState<HeatCell[]>([]);
  const [heatLoading, setHeatLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Reload the KPIs for this period and the one before whenever the dates change.
  useEffect(() => {
    const [prevStart, prevEnd] = previousWindow(start, end);
    setKpisLoading(true);
    Promise.all([
      fetchKpis(start, end),
      // The previous window may fall before the data starts; then there's simply nothing to compare.
      fetchKpis(prevStart, prevEnd).catch(() => []),
    ])
      .then(([now, before]) => { setKpis(now); setPrevious(before); setError(null); })
      .catch((e) => setError(e.message))
      .finally(() => setKpisLoading(false));
  }, [start, end]);

  // Reload the breakdown whenever the city, grouping or dates change.
  useEffect(() => {
    fetchLateOrders(city, start, end, by).then(setReport).catch((e) => setError(e.message));
  }, [city, start, end, by]);

  // The heatmap follows the same city as the breakdown.
  useEffect(() => {
    setHeatLoading(true);
    fetchHeatmap(city, start, end).then(setHeat).catch(() => setHeat([])).finally(() => setHeatLoading(false));
  }, [city, start, end]);

  const cities = useMemo(() => [...new Set(kpis.map((r) => r.city))].sort(), [kpis]);

  return (
    <div className="min-h-screen">
      <header className="border-b border-[var(--color-border)] bg-[var(--color-surface)]">
        <div className="mx-auto flex max-w-7xl flex-wrap items-end justify-between gap-3 px-6 py-3">
          <div>
            <h1 className="text-base font-semibold">Ops Copilot</h1>
            <p className="text-xs text-[var(--color-text-muted)]">{cities.length || 5} cities · synthetic orders</p>
          </div>
          <div className="text-right">
            <p className="mb-1 text-xs text-[var(--color-text-muted)]">{prettyRange(start, end)}</p>
            <div className="flex items-center gap-2 text-sm">
              <input type="date" className={input} value={start} onChange={(e) => setStart(e.target.value)} />
              <span className="text-[var(--color-text-muted)]">to</span>
              <input type="date" className={input} value={end} onChange={(e) => setEnd(e.target.value)} />
            </div>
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
        <KpiCards rows={kpis} previous={previous} loading={kpisLoading} />
        <CityTable rows={kpis} previous={previous} loading={kpisLoading} />
        <LateRateTrend rows={kpis} cities={cities} loading={kpisLoading} />
        <LatenessBreakdown report={report} cities={cities.length ? cities : [city]} city={city} by={by} onCity={setCity} onBy={setBy} />
        <Heatmap cells={heat} city={city} loading={heatLoading} />
      </main>
    </div>
  );
}
