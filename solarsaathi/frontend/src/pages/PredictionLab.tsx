import React, { useEffect, useState } from "react";
import { Activity, BarChart2, Database, RotateCcw, UploadCloud } from "lucide-react";
import {
  Area,
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { MlTab } from "../App";
import {
  Badge,
  Button,
  Card,
  ChartCard,
  EmptyState,
  ErrorBanner,
  ExplainabilityBox,
  FormField,
  LoadingState,
  PageHeader,
  ServiceStatusDot,
  StatCard,
  Tabs,
  useToast,
} from "../components/ui";
import { useDemo } from "../context/DemoContext";
import { useLang } from "../context/LangContext";
import { api } from "../lib/api";
import { CHART_COLORS, getChartAxis, tooltipStyle } from "../lib/chartTheme";
import { formatMonth, formatNum } from "../lib/format";
import type { DatasetOverview, ModelMetricsResponse, ReadinessResponse, ValidationPayload } from "../lib/types";

const DEFAULT_SINGLE = {
  circle: "Electrical Circle - I ,Bhubaneswar",
  tot_imp_units_kwh: 250,
  tot_exp_units_kwh: 140,
  bill_load: 2.0,
  sanc_load: 3.0,
  sol_inst_pack: 3.0,
  mru_type: "LTSOL",
  pstng_date_new: "2026-07-15",
  net_sol_met_date: "2026-05-08",
};

const INPUT_CLS =
  "h-10 w-full rounded-[10px] border border-line bg-white px-3 font-mono text-xs text-ink focus:border-solar-teal focus:outline-none dark:border-dark-border dark:bg-dark-secondary dark:text-white";

export default function PredictionLab({ initialTab = "performance", dark }: { initialTab?: MlTab; dark: boolean }) {
  const { push } = useToast();
  const { t } = useLang();
  const { demoMode, demoBundle } = useDemo();
  const [tab, setTab] = useState<MlTab>(initialTab);
  const [metrics, setMetrics] = useState<ModelMetricsResponse | null>(null);
  const [dsOverview, setDsOverview] = useState<DatasetOverview | null>(null);
  const [valData, setValData] = useState<ValidationPayload | null>(null);
  const [readiness, setReadiness] = useState<ReadinessResponse | null>(null);
  const [modelKey, setModelKey] = useState("pred_solar_gen_kwh");
  const [consumers, setConsumers] = useState<any[]>([]);
  const [selectedConsumer, setSelectedConsumer] = useState("");
  const [replay, setReplay] = useState<any>(null);
  const [singleForm, setSingleForm] = useState(DEFAULT_SINGLE);
  const [singlePred, setSinglePred] = useState<any>(null);
  const [predicting, setPredicting] = useState(false);
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [dedup, setDedup] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    setTab(initialTab);
  }, [initialTab]);

  useEffect(() => {
    api.mlMetrics().then(setMetrics).catch((e) => setErr(e.message));
    api.mlDatasetOverview().then(setDsOverview).catch(() => {});
    api.ready().then(setReadiness).catch(() => {});
    api
      .mlConsumers()
      .then((res) => {
        setConsumers(res.consumers);
        if (res.consumers.length > 0) setSelectedConsumer(res.consumers[0].anon_id);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    api.mlValidation(modelKey).then(setValData).catch((e) => setErr(e.message));
  }, [modelKey]);

  useEffect(() => {
    if (selectedConsumer) {
      api.mlReplay(selectedConsumer).then(setReplay).catch(() => setReplay(null));
    }
  }, [selectedConsumer]);

  const runSingle = async (e: React.FormEvent) => {
    e.preventDefault();
    setPredicting(true);
    setErr(null);
    try {
      const r = await api.mlPredictSingle(singleForm);
      setSinglePred(r);
      push(`Predicted ${r.pred_solar_gen_kwh} kWh (${r.model_name}).`);
    } catch (ex: any) {
      setErr(ex.message);
    } finally {
      setPredicting(false);
    }
  };

  const runBatch = async () => {
    if (!csvFile) return;
    setUploading(true);
    setErr(null);
    try {
      const blob = await api.mlPredictCsv(csvFile, dedup);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "TEAMID_S5_predictions.csv";
      a.click();
      URL.revokeObjectURL(url);
      push("Batch CSV scored and downloaded.");
    } catch (ex: any) {
      setErr(ex.message);
    } finally {
      setUploading(false);
    }
  };

  const axis = getChartAxis(dark);

  if (err && !metrics) return <ErrorBanner message={err} />;
  if (!metrics) return <LoadingState label={t.common.loading} />;

  const best = metrics.models.find((m) => m.name === metrics.selected_model) ?? metrics.models[0];
  const canPredict = singleForm.bill_load > 0 && singleForm.sanc_load > 0 && singleForm.tot_imp_units_kwh >= 0 && singleForm.tot_exp_units_kwh >= 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title={t.ml.title}
        subtitle={t.ml.subtitle}
        badge={`${metrics.version.toUpperCase()} Production Model`}
        badgeVariant="ml"
      />

      {err && <ErrorBanner message={err} />}

      <Tabs
        items={[
          { id: "dataset", label: t.ml.tabDataset, icon: <Database className="h-3.5 w-3.5" /> },
          { id: "performance", label: t.ml.tabPerformance, icon: <BarChart2 className="h-3.5 w-3.5" /> },
          { id: "explorer", label: t.ml.tabExplorer, icon: <UploadCloud className="h-3.5 w-3.5" /> },
          { id: "monitoring", label: t.ml.tabMonitoring, icon: <Activity className="h-3.5 w-3.5" /> },
        ]}
        active={tab}
        onChange={setTab}
      />

      {/* TAB 1: DATASET OVERVIEW */}
      {tab === "dataset" && (
        dsOverview ? (
          <div className="space-y-5">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <StatCard label="Total Records" value={formatNum(dsOverview.total_rows)} sub={`${formatNum(dsOverview.train_rows)} tr · ${formatNum(dsOverview.val_rows)} va · ${formatNum(dsOverview.test_rows)} te`} accent="navy" />
              <StatCard label="Solar Consumers" value={formatNum(dsOverview.total_consumers)} sub={`${dsOverview.train_consumers} / ${dsOverview.val_consumers} / ${dsOverview.test_consumers} (0 overlap)`} accent="teal" />
              <StatCard label="Engineered Features" value={String(dsOverview.engineered_features)} sub={`From ${dsOverview.raw_columns} raw columns`} accent="green" />
              <StatCard label="Zero-Gen Share" value={`${dsOverview.zero_target_pct}%`} sub={`${dsOverview.test_empty_dates} empty test dates kept`} accent="amber" />
            </div>

            <Card className="p-5">
              <div className="grid gap-4 text-xs sm:grid-cols-2 lg:grid-cols-4">
                <div><div className="text-ink-muted">Dataset</div><div className="mt-0.5 font-mono font-semibold text-ink dark:text-white">{dsOverview.dataset_name}</div></div>
                <div><div className="text-ink-muted">Target / Prediction</div><div className="mt-0.5 font-mono font-semibold text-solar-green">{dsOverview.target_column} → {dsOverview.prediction_column}</div></div>
                <div><div className="text-ink-muted">Date Range</div><div className="mt-0.5 font-mono font-semibold text-ink dark:text-white">{dsOverview.date_min} → {dsOverview.date_max}</div></div>
                <div><div className="text-ink-muted">Duplicates / Test Keys</div><div className="mt-0.5 font-mono font-semibold text-ink dark:text-white">{dsOverview.train_exact_dups} exact dups · {dsOverview.test_distinct_keys} keys</div></div>
              </div>
              <div className="mt-3 rounded-lg border border-solar-green/25 bg-solar-green/[0.06] px-3.5 py-2 text-xs font-medium text-solar-green dark:text-emerald-300">
                Validation status: {dsOverview.validation_status}
              </div>
            </Card>

            <Card className="overflow-hidden">
              <div className="border-b border-line px-5 py-3.5 dark:border-dark-border">
                <h3 className="text-[15px] font-semibold text-ink dark:text-white">{t.ml.schemaTitle}</h3>
                <p className="text-xs text-ink-secondary dark:text-slate-400">Raw consumer identifiers masked; withheld target-derived columns explicitly flagged</p>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-[13px]">
                  <thead className="bg-surface-secondary/70 text-[11px] uppercase tracking-wider text-ink-secondary dark:bg-dark-secondary dark:text-slate-300">
                    <tr>
                      <th className="px-4 py-2.5">Feature</th>
                      <th className="px-3 py-2.5">Type</th>
                      <th className="px-3 py-2.5">Missing</th>
                      <th className="px-3 py-2.5">Role</th>
                      <th className="px-4 py-2.5">Description</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-line dark:divide-dark-border">
                    {dsOverview.schema.map((col) => (
                      <tr key={col.column} className="hover:bg-surface-secondary/40 dark:hover:bg-dark-secondary/40">
                        <td className="px-4 py-2 font-mono text-xs font-semibold text-ink dark:text-white">{col.column}</td>
                        <td className="px-3 py-2 font-mono text-xs text-ink-secondary dark:text-slate-400">{col.dtype}</td>
                        <td className="px-3 py-2 font-mono text-xs tabular-nums">{col.missing_count} ({col.missing_pct}%)</td>
                        <td className="px-3 py-2">
                          <Badge variant={col.role === "Target" ? "ml" : col.role === "Withheld" ? "error" : col.role.startsWith("Key") ? "actual" : "neutral"}>
                            {col.role}
                          </Badge>
                        </td>
                        <td className="px-4 py-2 text-xs text-ink-secondary dark:text-slate-400">{col.description}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>
        ) : (
          <LoadingState label="Inspecting dataset schema..." />
        )
      )}

      {/* TAB 2: MODEL PERFORMANCE */}
      {tab === "performance" && (
        <div className="space-y-5">
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard label="Winner Model" value={metrics.version.toUpperCase()} sub={metrics.selected_model} accent="navy" />
            <StatCard label="5-Fold CV WAPE" value={`${best.cv_metrics.wape_pct.toFixed(2)}%`} sub={`MAE ${best.cv_metrics.mae.toFixed(2)} kWh`} accent="green" />
            <StatCard label="Holdout Val WAPE" value={`${best.val_metrics.wape_pct.toFixed(2)}%`} sub={`MAE ${best.val_metrics.mae.toFixed(2)} · RMSE ${best.val_metrics.rmse.toFixed(2)} kWh`} accent="teal" />
            <StatCard label="Holdout R²" value={best.val_metrics.r2.toFixed(3)} sub={`Trained ${(metrics.trained_at_utc || "").slice(0, 10)}`} accent="amber" />
          </div>

          <div className="flex flex-wrap gap-2 text-[11.5px] text-ink-secondary dark:text-slate-400">
            <span className="rounded-lg border border-line bg-white px-2.5 py-1 dark:border-dark-border dark:bg-dark-surface" title="Sum of absolute errors divided by sum of actuals; safe on zero-inflated targets."><strong>WAPE:</strong> Σ|y−ŷ| / Σ|y| (safe w/ zeros)</span>
            <span className="rounded-lg border border-line bg-white px-2.5 py-1 dark:border-dark-border dark:bg-dark-surface" title="Mean absolute error in kWh."><strong>MAE:</strong> Avg absolute kWh error</span>
            <span className="rounded-lg border border-line bg-white px-2.5 py-1 dark:border-dark-border dark:bg-dark-surface" title="Root mean squared error penalizes large outliers."><strong>RMSE:</strong> Outlier-weighted error</span>
            <span className="rounded-lg border border-line bg-white px-2.5 py-1 dark:border-dark-border dark:bg-dark-surface"><strong>Floor:</strong> ~{metrics.official_wape_floor?.wape_pct ?? 7}% (duplicate keys)</span>
          </div>

          <ChartCard title={t.ml.leaderboardTitle} subtitle="Strict 5-fold GroupKFold CV inside train/ for selection; holdout val/ reported honestly" badge="Actual Experiments" badgeVariant="ml">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-[13px]">
                <thead className="bg-surface-secondary/70 text-[11px] uppercase tracking-wider text-ink-secondary dark:bg-dark-secondary dark:text-slate-300">
                  <tr>
                    <th className="px-4 py-2.5">Model</th>
                    <th className="px-3 py-2.5">Type</th>
                    <th className="px-3 py-2.5 text-right">CV WAPE</th>
                    <th className="px-3 py-2.5 text-right">CV MAE</th>
                    <th className="px-3 py-2.5 text-right">Val WAPE</th>
                    <th className="px-3 py-2.5 text-right">Val MAE</th>
                    <th className="px-4 py-2.5 text-right">Val R²</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line tabular-nums dark:divide-dark-border">
                  {metrics.models.map((m) => {
                    const isWin = m.name === metrics.selected_model;
                    return (
                      <tr key={m.name} className={isWin ? "bg-solar-green/[0.06] font-semibold" : "hover:bg-surface-secondary/40 dark:hover:bg-dark-secondary/40"}>
                        <td className="px-4 py-2 text-xs text-ink dark:text-white">{m.name} {isWin && <Badge variant="ml" className="ml-1">Selected</Badge>}</td>
                        <td className="px-3 py-2 text-xs capitalize text-ink-secondary dark:text-slate-400">{m.kind}</td>
                        <td className="px-3 py-2 text-right font-mono text-xs">{m.cv_metrics.wape_pct.toFixed(2)}%</td>
                        <td className="px-3 py-2 text-right font-mono text-xs">{m.cv_metrics.mae.toFixed(2)}</td>
                        <td className="px-3 py-2 text-right font-mono text-xs">{m.val_metrics.wape_pct.toFixed(2)}%</td>
                        <td className="px-3 py-2 text-right font-mono text-xs">{m.val_metrics.mae.toFixed(2)}</td>
                        <td className="px-4 py-2 text-right font-mono text-xs">{m.val_metrics.r2.toFixed(3)}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </ChartCard>

          {valData && (
            <div className="space-y-5">
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="font-semibold text-ink-secondary">Diagnostics Model:</span>
                <select
                  value={modelKey}
                  onChange={(e) => setModelKey(e.target.value)}
                  className="h-9 rounded-lg border border-line bg-white px-3 text-xs font-medium text-ink dark:border-dark-border dark:bg-dark-secondary dark:text-white"
                >
                  {valData.available_models.map((m) => (
                    <option key={m.key} value={m.key}>{m.label}</option>
                  ))}
                </select>
                <span className="text-ink-muted">({valData.total_rows} holdout rows · {valData.wape_pct.toFixed(2)}% WAPE)</span>
              </div>

              <div className="grid gap-5 xl:grid-cols-2">
                <ChartCard title={t.ml.scatterTitle} subtitle="Points along the diagonal represent perfect agreement">
                  <div className="h-72">
                    <ResponsiveContainer width="100%" height="100%">
                      <ScatterChart margin={{ top: 10, right: 16, left: -4, bottom: 8 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke={axis.grid} />
                        <XAxis type="number" dataKey="actual" name="Actual" unit=" kWh" tick={{ fontSize: 11, fill: axis.tick }} />
                        <YAxis type="number" dataKey="predicted" name="Predicted" unit=" kWh" tick={{ fontSize: 11, fill: axis.tick }} />
                        <Tooltip cursor={{ strokeDasharray: "3 3" }} contentStyle={tooltipStyle(dark)} />
                        <ReferenceLine segment={[{ x: 0, y: 0 }, { x: 900, y: 900 }]} stroke={CHART_COLORS.amber} strokeDasharray="5 4" />
                        <Scatter name="Validation Bills" data={valData.scatter.slice(0, 600)} fill={CHART_COLORS.teal} fillOpacity={0.55} />
                      </ScatterChart>
                    </ResponsiveContainer>
                  </div>
                </ChartCard>

                <ChartCard title={t.ml.errorHistTitle} subtitle="Centered near 0; tails reflect anomaly meters">
                  <div className="h-72">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={valData.residual_hist} margin={{ top: 10, right: 12, left: -8, bottom: 8 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke={axis.grid} vertical={false} />
                        <XAxis dataKey="bin_center" tick={{ fontSize: 10.5, fill: axis.tick }} unit=" kWh" />
                        <YAxis tick={{ fontSize: 11, fill: axis.tick }} />
                        <Tooltip contentStyle={tooltipStyle(dark)} />
                        <Bar dataKey="count" name="Bills" fill={CHART_COLORS.navy} radius={[3, 3, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </ChartCard>

                <ChartCard title={t.ml.monthlyTitle} subtitle="166 unseen validation consumers across billing months">
                  <div className="h-72">
                    <ResponsiveContainer width="100%" height="100%">
                      <ComposedChart data={valData.monthly_actual_vs_pred.map((m) => ({ ...m, label: formatMonth(m.pstng_month) }))}>
                        <CartesianGrid strokeDasharray="3 3" stroke={axis.grid} vertical={false} />
                        <XAxis dataKey="label" tick={{ fontSize: 10.5, fill: axis.tick }} />
                        <YAxis tick={{ fontSize: 11, fill: axis.tick }} unit=" MWh" width={62} />
                        <Tooltip contentStyle={tooltipStyle(dark)} />
                        <Legend wrapperStyle={{ fontSize: 12 }} />
                        <Bar dataKey="actual_mwh" name="Actual (MWh)" fill={CHART_COLORS.navy} radius={[3, 3, 0, 0]} />
                        <Line type="monotone" dataKey="pred_mwh" name="Predicted (MWh)" stroke={CHART_COLORS.green} strokeWidth={2.4} dot={{ r: 3 }} />
                      </ComposedChart>
                    </ResponsiveContainer>
                  </div>
                </ChartCard>

                <ChartCard title={t.ml.importanceTitle} subtitle="Global split gain across 100 test-available features">
                  <div className="h-72">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={metrics.top_features.slice(0, 12)} layout="vertical" margin={{ left: 32, right: 16 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke={axis.grid} horizontal={false} />
                        <XAxis type="number" tick={{ fontSize: 10.5, fill: axis.tick }} />
                        <YAxis type="category" dataKey="feature" width={145} tick={{ fontSize: 10.5, fill: axis.tick }} />
                        <Tooltip contentStyle={tooltipStyle(dark)} />
                        <Bar dataKey="importance" name="Importance" fill={CHART_COLORS.green} radius={[0, 4, 4, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </ChartCard>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 3: PREDICTION EXPLORER */}
      {tab === "explorer" && (
        <div className="grid gap-5 xl:grid-cols-12">
          <Card className="p-6 xl:col-span-6">
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h3 className="text-[15px] font-semibold text-ink dark:text-white">{t.ml.singleScorerTitle}</h3>
                <p className="text-xs text-ink-secondary dark:text-slate-400">Uses trained {metrics.version.toUpperCase()} bundle (only test-available features)</p>
              </div>
              <div className="flex items-center gap-1">
                {demoMode && demoBundle?.sample_ml_input?.input && (
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => {
                      setSingleForm(demoBundle.sample_ml_input.input);
                      setSinglePred(null);
                      push("Loaded SYNTHETIC DEMO input (model metrics remain actual hackathon data).");
                    }}
                  >
                    Demo Sample
                  </Button>
                )}
                <Button variant="tertiary" size="sm" onClick={() => { setSingleForm(DEFAULT_SINGLE); setSinglePred(null); }}>
                  <RotateCcw className="h-3.5 w-3.5" /> Reset
                </Button>
              </div>
            </div>
            <form onSubmit={runSingle} className="space-y-4">
              <div className="grid grid-cols-2 gap-3.5">
                <FormField label="Grid Import" hint="kWh" required>
                  <input type="number" min={0} value={singleForm.tot_imp_units_kwh} onChange={(e) => setSingleForm({ ...singleForm, tot_imp_units_kwh: Number(e.target.value) })} className={INPUT_CLS} />
                </FormField>
                <FormField label="Grid Export" hint="kWh" required>
                  <input type="number" min={0} value={singleForm.tot_exp_units_kwh} onChange={(e) => setSingleForm({ ...singleForm, tot_exp_units_kwh: Number(e.target.value) })} className={INPUT_CLS} />
                </FormField>
                <FormField label="Billed Load" hint="kW" required>
                  <input type="number" step={0.1} min={0.1} value={singleForm.bill_load} onChange={(e) => setSingleForm({ ...singleForm, bill_load: Number(e.target.value) })} className={INPUT_CLS} />
                </FormField>
                <FormField label="Sanctioned Load" hint="kW" required>
                  <input type="number" step={0.1} min={0.1} value={singleForm.sanc_load} onChange={(e) => setSingleForm({ ...singleForm, sanc_load: Number(e.target.value) })} className={INPUT_CLS} />
                </FormField>
                <FormField label="SOL_INST_PACK" hint="0 = unrec.">
                  <input type="number" step={0.5} min={0} value={singleForm.sol_inst_pack} onChange={(e) => setSingleForm({ ...singleForm, sol_inst_pack: Number(e.target.value) })} className={INPUT_CLS} />
                </FormField>
                <FormField label="MRU Route Type">
                  <select value={singleForm.mru_type} onChange={(e) => setSingleForm({ ...singleForm, mru_type: e.target.value })} className={`${INPUT_CLS} font-sans`}>
                    <option value="LTSOL">LTSOL (Solar)</option>
                    <option value="0SPP">0SPP</option>
                    <option value="NSBM">NSBM</option>
                    <option value="REGULAR">REGULAR</option>
                  </select>
                </FormField>
                <FormField label="Bill Posting Date">
                  <input type="date" value={singleForm.pstng_date_new} onChange={(e) => setSingleForm({ ...singleForm, pstng_date_new: e.target.value })} className={INPUT_CLS} />
                </FormField>
                <FormField label="Net Meter Date">
                  <input type="date" value={singleForm.net_sol_met_date} onChange={(e) => setSingleForm({ ...singleForm, net_sol_met_date: e.target.value })} className={INPUT_CLS} />
                </FormField>
              </div>
              <Button type="submit" loading={predicting} disabled={!canPredict} className="w-full">
                Run ML Inference (pred_solar_gen_kwh)
              </Button>
            </form>
          </Card>

          <div className="space-y-5 xl:col-span-6">
            {singlePred ? (
              <>
                <Card className="border-solar-green/35 bg-solar-green/[0.06] p-6">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-solar-green">ML Prediction Output</div>
                  <div className="mt-1.5 text-4xl font-bold text-ink tabular-nums dark:text-white">
                    {singlePred.pred_solar_gen_kwh} <span className="text-lg font-medium text-ink-secondary">kWh</span>
                  </div>
                  {singlePred.pred_p10_kwh != null && singlePred.pred_p90_kwh != null && (
                    <div className="mt-2 text-xs font-semibold text-solar-teal">
                      80% Interval (P10–P90): {singlePred.pred_p10_kwh} – {singlePred.pred_p90_kwh} kWh
                    </div>
                  )}
                  <div className="mt-2 text-xs text-ink-secondary dark:text-slate-300">
                    Est. self-consumption: <strong>{singlePred.estimated_self_consumption_kwh} kWh</strong> · {singlePred.model_name} (trained on {singlePred.trained_on})
                  </div>
                </Card>
                <ExplainabilityBox data={singlePred.explanation} />
              </>
            ) : (
              <EmptyState
                title="No prediction run yet"
                description="Fill in the billing inputs on the left and click Run ML Inference to invoke the trained model."
              />
            )}

            <Card className="p-5">
              <h3 className="text-[15px] font-semibold text-ink dark:text-white">{t.ml.batchCsvTitle}</h3>
              <p className="mt-0.5 text-xs text-ink-secondary dark:text-slate-400">
                Requires <code className="font-mono">cons_code, pstng_date_new, tot_imp_units_kwh, tot_exp_units_kwh</code>. Empty dates preserved.
              </p>
              <div className="mt-3 flex flex-col gap-3 sm:flex-row sm:items-center">
                <input
                  type="file"
                  accept=".csv"
                  onChange={(e) => setCsvFile(e.target.files?.[0] ?? null)}
                  className="text-xs file:mr-3 file:rounded-lg file:border-0 file:bg-surface-secondary file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-ink"
                />
                <label className="flex items-center gap-1.5 text-xs text-ink-secondary">
                  <input type="checkbox" checked={dedup} onChange={(e) => setDedup(e.target.checked)} className="accent-solar-green" />
                  Deduplicate keys
                </label>
              </div>
              <Button variant="secondary" loading={uploading} disabled={!csvFile} onClick={runBatch} className="mt-3 w-full">
                <UploadCloud className="h-4 w-4" /> Score &amp; Download TEAMID_S5_predictions.csv
              </Button>
            </Card>
          </div>
        </div>
      )}

      {/* TAB 4: MODEL MONITORING */}
      {tab === "monitoring" && (
        <div className="space-y-5">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard label="Readiness" value={readiness?.ready ? "Ready" : "Check"} sub={metrics.selected_model} accent={readiness?.ready ? "green" : "amber"} />
            <StatCard label="Sep '26 Time Holdout" value={metrics.time_holdout_sep2026 ? `${metrics.time_holdout_sep2026.wape_pct}%` : "—"} sub={metrics.time_holdout_sep2026 ? `${metrics.time_holdout_sep2026.test_rows} active rows · MAE ${metrics.time_holdout_sep2026.mae_kwh}` : "—"} accent="amber" />
            <StatCard label="P10–P90 Coverage" value={metrics.interval_coverage ? `${metrics.interval_coverage.active_val_pct}%` : "—"} sub={metrics.interval_coverage ? `Active val (nominal ${metrics.interval_coverage.nominal_pct}%, overall ${metrics.interval_coverage.overall_val_pct}%)` : "—"} accent="teal" />
            <StatCard label="Clean-160 Slice" value={metrics.error_concentration ? `${metrics.error_concentration.clean_wape_pct}%` : "—"} sub="Diagnostic only (6 anomalies excl.)" accent="navy" />
          </div>

          <div className="rounded-xl border border-solar-amber/35 bg-solar-amber/[0.08] px-4 py-3 text-xs text-[#7A4B05] dark:bg-solar-amber/10 dark:text-amber-100">
            <strong>Drift disclosure:</strong> Statistical distribution-drift alerting (PSI/KS) is not deployed in this MVP. Monitoring below reflects actual holdout evaluation, temporal Sep 2026 holdout, and readiness checks only.
          </div>

          {readiness && (
            <Card className="p-5">
              <h3 className="mb-3 text-[15px] font-semibold text-ink dark:text-white">Artifact &amp; Service Readiness</h3>
              <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
                {readiness.checks.map((c) => (
                  <div key={c.key} className="flex items-center justify-between gap-2 rounded-xl border border-line px-3.5 py-2.5 dark:border-dark-border">
                    <div className="min-w-0">
                      <div className="truncate text-xs font-semibold text-ink dark:text-white">{c.label}</div>
                      <div className="truncate text-[11px] text-ink-muted">{c.detail}</div>
                    </div>
                    <ServiceStatusDot status={c.status} label={c.status === "available" ? "OK" : c.status === "warning" ? "Warn" : "Down"} />
                  </div>
                ))}
              </div>
            </Card>
          )}

          <Card className="p-5">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-[15px] font-semibold text-ink dark:text-white">12-Month Consumer Replay (Anonymised Val Account)</h3>
                <p className="text-xs text-ink-secondary dark:text-slate-400">Actual vs predicted generation with Split-Conformal P10–P90 bands</p>
              </div>
              <select
                value={selectedConsumer}
                onChange={(e) => setSelectedConsumer(e.target.value)}
                className="h-9 rounded-lg border border-line bg-white px-3 text-xs font-mono text-ink dark:border-dark-border dark:bg-dark-secondary dark:text-white"
              >
                {consumers.map((c) => (
                  <option key={c.anon_id} value={c.anon_id}>
                    {c.anon_id} {c.flagged_anomaly ? "⚠ anomaly" : ""} ({c.total_actual_kwh} kWh)
                  </option>
                ))}
              </select>
            </div>
            {replay ? (
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart data={replay.timeline.map((r: any) => ({ ...r, bandRange: r.p10_kwh != null && r.p90_kwh != null ? [r.p10_kwh, r.p90_kwh] : null }))}>
                    <CartesianGrid strokeDasharray="3 3" stroke={axis.grid} vertical={false} />
                    <XAxis dataKey="month" tick={{ fontSize: 11, fill: axis.tick }} />
                    <YAxis tick={{ fontSize: 11, fill: axis.tick }} unit=" kWh" width={64} />
                    <Tooltip contentStyle={tooltipStyle(dark)} />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    {replay.has_uncertainty_band && (
                      <Area type="monotone" dataKey="bandRange" name="P10–P90 Band" fill={CHART_COLORS.teal} fillOpacity={0.18} stroke="none" />
                    )}
                    <Line type="monotone" dataKey="actual_gen_kwh" name="Actual Gen (kWh)" stroke={CHART_COLORS.navy} strokeWidth={2.4} dot={{ r: 3 }} />
                    <Line type="monotone" dataKey="pred_gen_kwh" name="Predicted (kWh)" stroke={CHART_COLORS.green} strokeWidth={2.2} strokeDasharray="5 4" dot={{ r: 3 }} />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <LoadingState label="Loading replay..." />
            )}
          </Card>
        </div>
      )}
    </div>
  );
}
