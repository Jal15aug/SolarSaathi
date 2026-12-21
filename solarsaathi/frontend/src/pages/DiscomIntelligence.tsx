import React, { useEffect, useState } from "react";
import { Download, Info, MapPin, RotateCcw } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  Badge,
  Button,
  Card,
  ChartCard,
  ErrorBanner,
  LoadingState,
  PageHeader,
  StatCard,
  Tabs,
} from "../components/ui";
import { useLang } from "../context/LangContext";
import { api } from "../lib/api";
import { CHART_COLORS, CHART_SERIES, getChartAxis, tooltipStyle } from "../lib/chartTheme";
import { formatMonth, formatNum } from "../lib/format";

// Schematic relative positioning of Odisha's 5 real utility circles (NOT GPS GIS coordinates)
const CIRCLE_NODES: Array<{ match: string; short: string; x: number; y: number }> = [
  { match: "Dhenkanal", short: "Dhenkanal", x: 110, y: 65 },
  { match: "Cuttack", short: "Cuttack", x: 200, y: 92 },
  { match: "Paradeep", short: "Paradeep", x: 285, y: 122 },
  { match: "I ,Bhubaneswar", short: "BBSR Circle I", x: 168, y: 148 },
  { match: "II ,Bhubaneswar", short: "BBSR Circle II", x: 222, y: 168 },
];

export default function DiscomIntelligence({ dark }: { dark: boolean }) {
  const { t } = useLang();
  const [summary, setSummary] = useState<any>(null);
  const [anomalies, setAnomalies] = useState<any>(null);
  const [valMonthly, setValMonthly] = useState<any[]>([]);
  const [selectedCircles, setSelectedCircles] = useState<string[]>([]);
  const [focusedCircle, setFocusedCircle] = useState<string | null>(null);
  const [split, setSplit] = useState("all");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [activeOnly, setActiveOnly] = useState(false);
  const [anomType, setAnomType] = useState("exp_no_gen");
  const [tab, setTab] = useState<"analytics" | "explorer" | "heatmap" | "anomalies" | "quality">("analytics");
  const [err, setErr] = useState<string | null>(null);

  const load = () => {
    setErr(null);
    api
      .discomSummary({
        circles: selectedCircles.length ? selectedCircles : undefined,
        split,
        activeOnly,
        dateFrom: dateFrom || undefined,
        dateTo: dateTo || undefined,
      })
      .then(setSummary)
      .catch((e) => setErr(e.message));
  };

  useEffect(load, [selectedCircles, split, activeOnly, dateFrom, dateTo]);
  useEffect(() => {
    api
      .discomAnomalies(anomType, selectedCircles.length ? selectedCircles : undefined)
      .then(setAnomalies)
      .catch((e) => setErr(e.message));
  }, [anomType, selectedCircles]);
  useEffect(() => {
    api.mlValidation("pred_solar_gen_kwh").then((d) => setValMonthly(d.monthly_actual_vs_pred)).catch(() => {});
  }, []);

  if (err && !summary) return <ErrorBanner message={err} onRetry={load} />;
  if (!summary) return <LoadingState label={t.common.loading} />;

  const axis = getChartAxis(dark);
  const k = summary.kpis;
  const toggleCircle = (c: string) =>
    setSelectedCircles((prev) => (prev.includes(c) ? prev.filter((x) => x !== c) : [...prev, c]));
  const resetFilters = () => {
    setSelectedCircles([]);
    setFocusedCircle(null);
    setSplit("all");
    setDateFrom("");
    setDateTo("");
    setActiveOnly(false);
  };
  const maxHeat = Math.max(1, ...summary.heatmap.flatMap((r: any) => Object.values(r.values) as number[]));
  const focusedStats = focusedCircle ? summary.circles.find((c: any) => c.circle === focusedCircle) : null;

  return (
    <div className="space-y-6">
      <PageHeader
        title={t.discom.title}
        subtitle={t.discom.subtitle}
        badge={t.common.actualBadge}
        badgeVariant="actual"
        actions={
          <a
            href={`/api/discom/export${selectedCircles.length ? `?${selectedCircles.map((c) => `circles=${encodeURIComponent(c)}`).join("&")}` : ""}`}
            className="inline-flex h-10 items-center gap-2 rounded-[10px] bg-navy-900 px-4 text-[13px] font-semibold text-white hover:bg-navy-800 dark:bg-solar-amber dark:text-navy-950"
          >
            <Download className="h-4 w-4" /> {t.common.exportCsv}
          </a>
        }
      />

      {/* Filter Toolbar */}
      <Card className="p-4">
        <div className="flex flex-wrap items-center gap-3 text-xs">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="font-semibold text-ink-secondary">Circles:</span>
            {summary.available_circles.map((c: string) => {
              const active = selectedCircles.includes(c);
              const short = c.replace("Electrical Circle", "").replace(/^[\s,-]+/, "");
              return (
                <button
                  key={c}
                  onClick={() => toggleCircle(c)}
                  className={`rounded-full border px-2.5 py-1 text-[11px] font-semibold transition-colors ${
                    active
                      ? "border-solar-teal bg-solar-teal/15 text-solar-teal dark:text-teal-300"
                      : "border-line bg-white text-ink-secondary hover:bg-surface-secondary dark:border-dark-border dark:bg-dark-secondary dark:text-slate-300"
                  }`}
                >
                  {short}
                </button>
              );
            })}
          </div>
          <div className="ml-auto flex flex-wrap items-center gap-2">
            <select value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} aria-label="Start month" className="h-8 rounded-lg border border-line bg-white px-2 text-xs dark:border-dark-border dark:bg-dark-secondary dark:text-white">
              <option value="">From: All</option>
              {(summary.available_months ?? []).map((m: string) => <option key={m} value={m}>{formatMonth(m)}</option>)}
            </select>
            <select value={dateTo} onChange={(e) => setDateTo(e.target.value)} aria-label="End month" className="h-8 rounded-lg border border-line bg-white px-2 text-xs dark:border-dark-border dark:bg-dark-secondary dark:text-white">
              <option value="">To: All</option>
              {(summary.available_months ?? []).map((m: string) => <option key={m} value={m}>{formatMonth(m)}</option>)}
            </select>
            <select value={split} onChange={(e) => setSplit(e.target.value)} aria-label="Data split" className="h-8 rounded-lg border border-line bg-white px-2 text-xs dark:border-dark-border dark:bg-dark-secondary dark:text-white">
              <option value="all">train + val</option>
              <option value="train">train only</option>
              <option value="val">val only</option>
            </select>
            <label className="flex items-center gap-1.5 text-ink dark:text-slate-200">
              <input type="checkbox" checked={activeOnly} onChange={(e) => setActiveOnly(e.target.checked)} className="accent-solar-green" />
              {t.discom.activeOnly}
            </label>
            <Button variant="tertiary" size="sm" onClick={resetFilters}><RotateCcw className="h-3.5 w-3.5" /> {t.common.reset}</Button>
          </div>
        </div>
      </Card>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label={t.command.kpiConsumers} value={formatNum(k.consumers)} sub={`${formatNum(k.bills)} bills`} accent="navy" />
        <StatCard label={t.command.kpiGen} value={`${formatNum(k.total_gen_mwh, 1)}`} sub={`MWh · ${formatNum(k.active_bills)} active bills`} accent="green" />
        <StatCard label="Grid Export" value={`${formatNum(k.total_exp_mwh, 1)}`} sub={`MWh · ${k.export_share_pct}% exported`} accent="teal" />
        <StatCard label={t.discom.kpiSelfConsumed} value={`${formatNum(k.self_consumed_mwh, 1)}`} sub="MWh used directly onsite" accent="amber" />
      </div>

      <Tabs
        items={[
          { id: "analytics", label: "Trends & Circles" },
          { id: "explorer", label: "Odisha Circle Explorer" },
          { id: "heatmap", label: "Circle × Month Heatmap" },
          { id: "anomalies", label: "Anomaly Queue" },
          { id: "quality", label: "Data Quality & Mix" },
        ]}
        active={tab}
        onChange={setTab}
      />

      {tab === "analytics" && (
        <div className="grid gap-5 xl:grid-cols-2">
          <ChartCard title="Monthly Generation vs Export (MWh)">
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={summary.monthly.map((m: any) => ({ ...m, label: formatMonth(m.pstng_month) }))}>
                  <CartesianGrid strokeDasharray="3 3" stroke={axis.grid} vertical={false} />
                  <XAxis dataKey="label" tick={{ fontSize: 10.5, fill: axis.tick }} />
                  <YAxis tick={{ fontSize: 11, fill: axis.tick }} unit=" MWh" width={62} />
                  <Tooltip contentStyle={tooltipStyle(dark)} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Bar dataKey="gen_mwh" name="Generation (MWh)" fill={CHART_COLORS.green} radius={[3, 3, 0, 0]} />
                  <Bar dataKey="exp_mwh" name="Export (MWh)" fill={CHART_COLORS.navy} radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </ChartCard>

          <ChartCard title="Sorted Circle Comparison (Total Gen kWh)" subtitle="Aggregate reported generation across existing solar consumers">
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={summary.circles.map((c: any) => ({ ...c, short: c.circle.replace("Electrical Circle", "").replace(/^[\s,-]+/, "") }))}
                  layout="vertical"
                  margin={{ left: 28, right: 20 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke={axis.grid} horizontal={false} />
                  <XAxis type="number" tick={{ fontSize: 10.5, fill: axis.tick }} />
                  <YAxis type="category" dataKey="short" width={115} tick={{ fontSize: 11, fill: axis.tick }} />
                  <Tooltip contentStyle={tooltipStyle(dark)} />
                  <Bar dataKey="total_gen_kwh" name="Total Gen (kWh)" fill={CHART_COLORS.teal} radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </ChartCard>

          <ChartCard className="xl:col-span-2" title="Holdout Validation: Monthly Actual vs Predicted (MWh)" subtitle="Unseen validation consumers (val/, 166 accounts)" badge="ML Prediction" badgeVariant="ml">
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={valMonthly.map((m) => ({ ...m, label: formatMonth(m.pstng_month) }))}>
                  <CartesianGrid strokeDasharray="3 3" stroke={axis.grid} vertical={false} />
                  <XAxis dataKey="label" tick={{ fontSize: 11, fill: axis.tick }} />
                  <YAxis tick={{ fontSize: 11, fill: axis.tick }} unit=" MWh" width={62} />
                  <Tooltip contentStyle={tooltipStyle(dark)} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Line type="monotone" dataKey="actual_mwh" name="Actual (MWh)" stroke={CHART_COLORS.navy} strokeWidth={2.5} dot={{ r: 3 }} />
                  <Line type="monotone" dataKey="pred_mwh" name="Predicted (MWh)" stroke={CHART_COLORS.green} strokeWidth={2.3} strokeDasharray="5 4" dot={{ r: 3 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </ChartCard>
        </div>
      )}

      {tab === "explorer" && (
        <div className="space-y-4">
          <div className="flex items-start gap-2.5 rounded-xl border border-solar-amber/35 bg-solar-amber/[0.08] px-4 py-3 text-xs text-[#7A4B05] dark:bg-solar-amber/10 dark:text-amber-100">
            <Info className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{t.discom.mapMissingNotice}</span>
          </div>

          <div className="grid gap-5 lg:grid-cols-12">
            <Card className="p-5 lg:col-span-7">
              <div className="mb-3 flex items-center justify-between">
                <h3 className="text-[15px] font-semibold text-ink dark:text-white">{t.discom.mapTitle}</h3>
                {focusedCircle && (
                  <Button variant="tertiary" size="sm" onClick={() => setFocusedCircle(null)}>Clear Selection</Button>
                )}
              </div>
              <svg viewBox="0 0 380 230" className="w-full rounded-xl border border-line bg-surface-secondary/50 dark:border-dark-border dark:bg-dark-secondary/40">
                <text x="16" y="24" fill={dark ? "#94A3B8" : "#52647A"} fontSize="10" fontWeight="600">
                  RELATIVE UTILITY CIRCLE LAYOUT (SCHEMATIC — NOT GIS)
                </text>
                {/* Connecting grid arcs */}
                <path d="M110,65 Q155,70 200,92 Q242,108 285,122" fill="none" stroke={dark ? "#334155" : "#CBD5E1"} strokeDasharray="4 4" />
                <path d="M200,92 L168,148 L222,168" fill="none" stroke={dark ? "#334155" : "#CBD5E1"} strokeDasharray="4 4" />
                {CIRCLE_NODES.map((node) => {
                  const row = summary.circles.find((c: any) => c.circle.includes(node.match));
                  const val = row ? row.total_gen_kwh : 0;
                  const maxG = Math.max(1, ...summary.circles.map((c: any) => c.total_gen_kwh));
                  const r = row ? 14 + (val / maxG) * 18 : 12;
                  const active = row && focusedCircle === row.circle;
                  return (
                    <g
                      key={node.match}
                      className={row ? "cursor-pointer" : "opacity-40"}
                      onClick={() => row && setFocusedCircle(row.circle)}
                    >
                      <circle
                        cx={node.x}
                        cy={node.y}
                        r={r}
                        fill={active ? CHART_COLORS.amber : CHART_COLORS.teal}
                        fillOpacity={active ? 0.92 : 0.78}
                        stroke={active ? CHART_COLORS.navy : "#FFFFFF"}
                        strokeWidth={active ? 3 : 2}
                      />
                      <text x={node.x} y={node.y + 3} textAnchor="middle" fill="#FFFFFF" fontSize="9.5" fontWeight="700">
                        {row ? `${Math.round(val / 1000)}k` : "—"}
                      </text>
                      <text x={node.x} y={node.y + r + 13} textAnchor="middle" fill={dark ? "#E2E8F0" : "#102A43"} fontSize="10" fontWeight="600">
                        {node.short}
                      </text>
                    </g>
                  );
                })}
              </svg>
            </Card>

            <Card className="p-5 lg:col-span-5">
              <div className="mb-3 flex items-center gap-2">
                <MapPin className="h-4 w-4 text-solar-teal" />
                <h3 className="text-[15px] font-semibold text-ink dark:text-white">Circle Detail Panel</h3>
              </div>
              {focusedStats ? (
                <div className="space-y-3 text-sm">
                  <div className="text-base font-bold text-ink dark:text-white">{focusedStats.circle}</div>
                  <div className="grid grid-cols-2 gap-3 tabular-nums">
                    <div className="rounded-lg bg-surface-secondary/70 p-3 dark:bg-dark-secondary"><div className="text-[11px] text-ink-muted">Consumers</div><div className="font-mono text-lg font-bold">{focusedStats.consumers}</div></div>
                    <div className="rounded-lg bg-surface-secondary/70 p-3 dark:bg-dark-secondary"><div className="text-[11px] text-ink-muted">Active Bills</div><div className="font-mono text-lg font-bold">{focusedStats.active_bills}</div></div>
                    <div className="rounded-lg bg-surface-secondary/70 p-3 dark:bg-dark-secondary"><div className="text-[11px] text-ink-muted">Total Gen</div><div className="font-mono text-lg font-bold text-solar-green">{formatNum(focusedStats.total_gen_kwh, 0)} kWh</div></div>
                    <div className="rounded-lg bg-surface-secondary/70 p-3 dark:bg-dark-secondary"><div className="text-[11px] text-ink-muted">Total Export</div><div className="font-mono text-lg font-bold text-solar-teal">{formatNum(focusedStats.total_exp_kwh, 0)} kWh</div></div>
                  </div>
                  <Button
                    variant="secondary"
                    size="sm"
                    className="w-full"
                    onClick={() => setSelectedCircles([focusedStats.circle])}
                  >
                    Filter Dashboard to This Circle
                  </Button>
                </div>
              ) : (
                <p className="text-xs leading-relaxed text-ink-secondary dark:text-slate-400">
                  Click any circle node on the schematic to inspect consumer counts, active bills, generation, and export totals.
                </p>
              )}
            </Card>
          </div>
        </div>
      )}

      {tab === "heatmap" && (
        <ChartCard title="Circle × Month Solar Generation Heatmap (MWh)" subtitle="Darker green indicates higher aggregate generation">
          <div className="overflow-x-auto">
            <table className="w-full border-separate border-spacing-1 text-[11px]">
              <thead>
                <tr>
                  <th className="py-2 pr-3 text-left font-semibold text-ink-secondary">Circle</th>
                  {summary.heatmap_months.map((m: string) => (
                    <th key={m} className="min-w-[54px] text-center font-semibold text-ink-muted">{formatMonth(m)}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {summary.heatmap.map((row: any) => (
                  <tr key={row.circle}>
                    <td className="whitespace-nowrap pr-3 font-medium text-ink dark:text-white">{row.circle}</td>
                    {summary.heatmap_months.map((m: string) => {
                      const val = row.values[m] ?? 0;
                      const alpha = val === 0 ? 0.05 : Math.min(0.92, 0.14 + (val / maxHeat) * 0.78);
                      return (
                        <td
                          key={m}
                          className="rounded-md py-2 text-center font-mono tabular-nums"
                          style={{
                            backgroundColor: `rgba(22, 134, 91, ${alpha.toFixed(2)})`,
                            color: alpha > 0.52 ? "#FFFFFF" : dark ? "#E2E8F0" : "#102A43",
                          }}
                        >
                          {val > 0 ? val.toFixed(1) : "—"}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </ChartCard>
      )}

      {tab === "anomalies" && (
        <Card className="p-5">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-[15px] font-semibold text-ink dark:text-white">Meter Anomaly Inspection Queue</h3>
              <p className="text-xs text-ink-secondary dark:text-slate-400">Flagged via explicit rule thresholds on anonymised accounts (never named publicly)</p>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {[["exp_no_gen", "Export > 0, Gen = 0"], ["high_gen_no_exp", "Gen > 200, Export < 1"], ["ml_residual", "Largest ML Residuals"]].map(([id, label]) => (
                <button
                  key={id}
                  onClick={() => setAnomType(id)}
                  className={`rounded-full border px-3 py-1 text-[11px] font-semibold ${
                    anomType === id ? "border-solar-amber bg-solar-amber/15 text-[#9A6008] dark:text-solar-yellow" : "border-line text-ink-secondary dark:border-dark-border dark:text-slate-300"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>
          {anomalies ? (
            <div className="overflow-x-auto">
              <div className="mb-2 text-xs text-ink-secondary">Showing top <strong>{anomalies.rows.length}</strong> of <strong>{anomalies.count}</strong> flagged bills.</div>
              <table className="w-full text-left text-xs">
                <thead className="border-b border-line text-[11px] uppercase text-ink-muted dark:border-dark-border">
                  <tr><th className="py-2">Anon ID</th><th>Division</th><th>Month</th><th>Import</th><th>Export</th><th>Actual Gen</th>{anomType === "ml_residual" && <><th>Pred</th><th>|Err|</th></>}</tr>
                </thead>
                <tbody className="divide-y divide-line font-mono tabular-nums dark:divide-dark-border">
                  {anomalies.rows.map((r: any, idx: number) => (
                    <tr key={idx}>
                      <td className="py-2 font-sans"><Badge variant="neutral">{r.anon_id}</Badge></td>
                      <td className="font-sans text-ink-secondary dark:text-slate-400">{r.division}</td>
                      <td>{r.pstng_month}</td><td>{r.tot_imp_units_kwh}</td><td className="text-solar-green">{r.tot_exp_units_kwh}</td><td>{r.tot_sol_gen_units_kwh}</td>
                      {anomType === "ml_residual" && <><td>{r.pred_solar_gen_kwh}</td><td className="font-bold text-status-error">{r.abs_error_kwh}</td></>}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : <LoadingState label="Scanning meter anomalies..." />}
        </Card>
      )}

      {tab === "quality" && (
        <div className="space-y-5">
          <Card className="p-5">
            <h3 className="mb-3 text-[15px] font-semibold text-ink dark:text-white">Field Completeness (Filtered Selection)</h3>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {(summary.data_quality ?? []).map((q: any) => (
                <div key={q.field} className="rounded-xl border border-line p-3 dark:border-dark-border">
                  <div className="flex justify-between text-xs"><span className="font-mono font-semibold">{q.field}</span><span className="font-mono text-solar-green">{q.complete_pct}%</span></div>
                  <div className="mt-2 h-2 overflow-hidden rounded-full bg-surface-secondary dark:bg-dark-secondary"><div className="h-full bg-solar-teal" style={{ width: `${q.complete_pct}%` }} /></div>
                  <div className="mt-1 text-[11px] text-ink-muted">{q.missing} missing rows</div>
                </div>
              ))}
            </div>
          </Card>

          <div className="grid gap-5 md:grid-cols-2">
            <ChartCard title="Tariff Category Mix">
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart><Pie data={summary.tariff_mix} dataKey="consumers" nameKey="ucrate_cat" innerRadius={48} outerRadius={80}>{summary.tariff_mix.map((_: any, i: number) => <Cell key={i} fill={CHART_SERIES[i % CHART_SERIES.length]} />)}</Pie><Tooltip contentStyle={tooltipStyle(dark)} /><Legend wrapperStyle={{ fontSize: 12 }} /></PieChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>
            <ChartCard title="Supply Phase Mix">
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart><Pie data={summary.phase_mix} dataKey="consumers" nameKey="phase_supply_type" innerRadius={48} outerRadius={80}>{summary.phase_mix.map((_: any, i: number) => <Cell key={i} fill={CHART_SERIES[i % CHART_SERIES.length]} />)}</Pie><Tooltip contentStyle={tooltipStyle(dark)} /><Legend wrapperStyle={{ fontSize: 12 }} /></PieChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>
          </div>
        </div>
      )}
    </div>
  );
}
