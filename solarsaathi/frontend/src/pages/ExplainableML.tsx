import React, { useEffect, useState } from "react";
import { AlertTriangle, Info, Sparkles } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge, Card, ChartCard, ErrorBanner, LoadingState, PageHeader, StatCard } from "../components/ui";
import { useLang } from "../context/LangContext";
import { api } from "../lib/api";
import { CHART_COLORS, CHART_SERIES, getChartAxis, tooltipStyle } from "../lib/chartTheme";
import type { ModelMetricsResponse, ValidationPayload } from "../lib/types";

export default function ExplainableML({ dark }: { dark: boolean }) {
  const { t } = useLang();
  const [metrics, setMetrics] = useState<ModelMetricsResponse | null>(null);
  const [valData, setValData] = useState<ValidationPayload | null>(null);
  const [consumers, setConsumers] = useState<any[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [replay, setReplay] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    api.mlMetrics().then(setMetrics).catch((e) => setErr(e.message));
    api.mlValidation("pred_solar_gen_kwh").then(setValData).catch(() => {});
    api.mlConsumers().then((res) => {
      setConsumers(res.consumers);
      if (res.consumers.length > 0) setSelectedId(res.consumers[0].anon_id);
    }).catch(() => {});
  }, []);

  useEffect(() => {
    if (selectedId) api.mlReplay(selectedId).then(setReplay).catch(() => setReplay(null));
  }, [selectedId]);

  if (err && !metrics) return <ErrorBanner message={err} />;
  if (!metrics) return <LoadingState label={t.common.loading} />;

  const axis = getChartAxis(dark);
  const weights = Object.entries(metrics.blend_weights ?? {}).map(([name, value]) => ({ name, value }));
  const ec = metrics.error_concentration;
  const peakRow = replay?.timeline?.reduce((best: any, cur: any) => (!best || cur.abs_error_kwh > best.abs_error_kwh ? cur : best), null);

  return (
    <div className="space-y-6">
      <PageHeader
        title={t.explainable.title}
        subtitle={t.explainable.subtitle}
        badge={t.common.aiBadge}
        badgeVariant="ai"
      />

      {/* Explicit Global vs Local Disclaimer */}
      <div className="flex items-start gap-2.5 rounded-xl border border-solar-teal/30 bg-solar-teal/[0.06] px-4 py-3 text-xs text-ink dark:text-slate-200">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-solar-teal" />
        <span>{t.explainable.disclaimer}</span>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Production Bundle" value={metrics.version.toUpperCase()} sub={metrics.selected_model} accent="navy" />
        <StatCard label="Feature Count" value={String(metrics.feature_count)} sub="0 forbidden target columns" accent="green" />
        <StatCard label="Top-3 Error Share" value={ec ? `${ec.top_3_consumers_share_pct}%` : "—"} sub={ec ? `Top 5 consumers = ${ec.top_5_consumers_share_pct}%` : ""} accent="amber" />
        <StatCard label="Clean-160 WAPE" value={ec ? `${ec.clean_wape_pct}%` : "—"} sub="Diagnostic slice (not headline)" accent="teal" />
      </div>

      <div className="grid gap-5 xl:grid-cols-12">
        <ChartCard
          className="xl:col-span-7"
          title={t.explainable.globalChartTitle}
          subtitle="Aggregate importance across non-target billing features — NOT causal effects"
          badge="Global Only"
          badgeVariant="actual"
        >
          <div className="h-96">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={metrics.top_features.slice(0, 15)} layout="vertical" margin={{ left: 36, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={axis.grid} horizontal={false} />
                <XAxis type="number" tick={{ fontSize: 11, fill: axis.tick }} />
                <YAxis type="category" dataKey="feature" width={155} tick={{ fontSize: 10.5, fill: axis.tick }} />
                <Tooltip contentStyle={tooltipStyle(dark)} />
                <Bar dataKey="importance" name="Relative Importance" fill={CHART_COLORS.teal} radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard
          className="xl:col-span-5"
          title={t.explainable.weightsTitle}
          subtitle="SLSQP simplex weights fit strictly inside 5-fold train/ CV"
          badge={`${metrics.version.toUpperCase()} Blend`}
          badgeVariant="ml"
        >
          {weights.length > 0 ? (
            <>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={weights} dataKey="value" nameKey="name" innerRadius={56} outerRadius={88} paddingAngle={2}>
                      {weights.map((_, i) => <Cell key={i} fill={CHART_SERIES[i % CHART_SERIES.length]} />)}
                    </Pie>
                    <Tooltip formatter={(v: number) => `${(v * 100).toFixed(2)}%`} contentStyle={tooltipStyle(dark)} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-2 space-y-2">
                {weights.map((w, i) => (
                  <div key={w.name} className="flex items-center justify-between text-xs">
                    <span className="flex items-center gap-2 text-ink-secondary dark:text-slate-300">
                      <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: CHART_SERIES[i % CHART_SERIES.length] }} />
                      {w.name}
                    </span>
                    <span className="font-mono font-bold tabular-nums text-ink dark:text-white">{(w.value * 100).toFixed(2)}%</span>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <p className="text-xs text-ink-secondary">Single model selected.</p>
          )}
        </ChartCard>
      </div>

      {/* What Influenced This Prediction? */}
      <Card className="p-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-solar-teal" />
            <div>
              <h3 className="text-[15px] font-semibold text-ink dark:text-white">{t.explainable.inspectorTitle}</h3>
              <p className="text-xs text-ink-secondary dark:text-slate-400">{t.explainable.inspectorDesc}</p>
            </div>
          </div>
          <select
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="h-9 rounded-lg border border-line bg-white px-3 font-mono text-xs text-ink dark:border-dark-border dark:bg-dark-secondary dark:text-white"
          >
            {consumers.map((c) => (
              <option key={c.anon_id} value={c.anon_id}>
                {c.anon_id} ({c.total_actual_kwh} kWh) {c.flagged_anomaly ? "⚠" : ""}
              </option>
            ))}
          </select>
        </div>
        {peakRow ? (
          <div className="grid gap-4 md:grid-cols-2">
            <div className="space-y-2.5 rounded-xl border border-line bg-surface-secondary/40 p-4 text-xs dark:border-dark-border dark:bg-dark-secondary/40">
              <div className="font-semibold text-ink dark:text-white">Largest-Error Billing Month: {peakRow.month}</div>
              <div className="grid grid-cols-2 gap-2 font-mono tabular-nums">
                <div>Import: <strong>{peakRow.import_kwh} kWh</strong></div>
                <div>Export: <strong className="text-solar-green">{peakRow.export_kwh} kWh</strong></div>
                <div>Actual Gen: <strong>{peakRow.actual_gen_kwh} kWh</strong></div>
                <div>Predicted: <strong className="text-solar-teal">{peakRow.pred_gen_kwh} kWh</strong></div>
                <div>|Error|: <strong className="text-status-error">{peakRow.abs_error_kwh} kWh</strong></div>
                <div>Band: <strong>{peakRow.p10_kwh}–{peakRow.p90_kwh}</strong></div>
              </div>
              {peakRow.anomaly && (
                <Badge variant="warning"><AlertTriangle className="h-3 w-3" /> Meter anomaly regime flagged</Badge>
              )}
            </div>
            <div className="rounded-xl border border-solar-amber/35 bg-solar-amber/[0.08] p-4 text-xs leading-relaxed text-[#7A4B05] dark:bg-solar-amber/10 dark:text-amber-100">
              <strong>Per-record explanation limit:</strong> Because the production model blends four multi-seed tree/residual estimators (GBR, bagged HGB, ExtraTrees, RF), exact additive SHAP attributions per bill are <strong>not</strong> currently bundled. The figures at left show the observed physical readings (grid export, import, and conformal uncertainty width) alongside whether this bill falls in an anomaly regime.
            </div>
          </div>
        ) : (
          <p className="text-xs text-ink-secondary">Select a validation consumer above.</p>
        )}
      </Card>

      {/* Regime Error Table + Non-Causal Disclosure */}
      <div className="grid gap-5 lg:grid-cols-2">
        {valData && (
          <Card className="overflow-hidden">
            <div className="border-b border-line px-5 py-3.5 dark:border-dark-border">
              <h3 className="text-[15px] font-semibold text-ink dark:text-white">{t.explainable.regimeTitle}</h3>
            </div>
            <table className="w-full text-left text-[13px]">
              <thead className="bg-surface-secondary/70 text-[11px] uppercase tracking-wider text-ink-secondary dark:bg-dark-secondary dark:text-slate-300">
                <tr><th className="px-4 py-2.5">Regime</th><th className="px-3 py-2.5 text-right">Rows</th><th className="px-4 py-2.5 text-right">MAE (kWh)</th></tr>
              </thead>
              <tbody className="divide-y divide-line font-mono tabular-nums dark:divide-dark-border">
                {valData.regime_breakdown.map((r) => (
                  <tr key={r.regime}>
                    <td className="px-4 py-2.5 font-sans text-xs font-medium text-ink dark:text-white">{r.regime}</td>
                    <td className="px-3 py-2.5 text-right text-xs">{r.rows}</td>
                    <td className="px-4 py-2.5 text-right text-xs">{r.mae_kwh.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        )}

        <Card className="p-5 space-y-3">
          <h3 className="text-[15px] font-semibold text-ink dark:text-white">{t.explainable.batchLagTitle}</h3>
          <ul className="list-disc space-y-2 pl-5 text-xs leading-relaxed text-ink-secondary dark:text-slate-300">
            <li><strong className="text-ink dark:text-white">Batch scoring vs live forecasting:</strong> Feature builder uses non-causal same-consumer features (<code className="font-mono">next_imp_kwh</code>, <code className="font-mono">next_exp_kwh</code>, centered <code className="font-mono">rolling3_*</code>) computed strictly from test-available inputs. Zero target leakage — valid for Problem 5 batch billing-period scoring, but <strong>not causal</strong> for forecasting an open month before the next bill arrives.</li>
            <li><strong className="text-ink dark:text-white">Duplicate-key floor:</strong> Official Data Guide p. 14 notes ~7% irreducible WAPE floor from repeated <code className="font-mono">(cons_code, pstng_date_new)</code> keys with differing hidden values.</li>
            <li><strong className="text-ink dark:text-white">Residual self-consumption:</strong> Predicting <code className="font-mono">export + E[self_cons]</code> assumes <code className="font-mono">generation ≥ export</code>, which holds on 99.5% of active labeled bills.</li>
          </ul>
        </Card>
      </div>
    </div>
  );
}
