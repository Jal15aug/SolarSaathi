import React, { useEffect, useState } from "react";
import {
  Activity,
  ArrowRight,
  BarChart3,
  CheckCircle2,
  Download,
  FlaskConical,
  RefreshCw,
  ShieldCheck,
  TrendingDown,
  Users,
  Zap,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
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
  LoadingState,
  PageHeader,
  ServiceStatusDot,
  StatCard,
  useToast,
} from "../components/ui";
import { api } from "../lib/api";
import { CHART_COLORS, getChartAxis, tooltipStyle } from "../lib/chartTheme";
import { formatMonth, formatNum } from "../lib/format";
import { I18N, type Lang, type PageId } from "../lib/i18n";
import type { OverviewData, ReadinessResponse } from "../lib/types";

export default function ExecutiveCommandCentre({
  onNavigate,
  readiness,
  onRefreshReadiness,
  dark,
  lang = "en",
}: {
  onNavigate: (id: PageId, mlTab?: MlTab) => void;
  readiness: ReadinessResponse | null;
  onRefreshReadiness?: () => void;
  dark: boolean;
  lang?: Lang;
}) {
  const t = I18N[lang];
  const { push } = useToast();
  const [data, setData] = useState<OverviewData | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const load = async (isRefresh = false) => {
    if (isRefresh) setRefreshing(true);
    else setLoading(true);
    setErr(null);
    try {
      const res = await api.overview();
      setData(res);
      if (isRefresh) {
        onRefreshReadiness?.();
        push("Command Centre refreshed from live APIs.");
      }
    } catch (e: any) {
      setErr(e.message || "Unable to load overview data.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    load(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const exportCsv = () => {
    if (!data) return;
    const header = "month,generation_mwh,export_mwh,import_mwh,active_bills,total_bills\n";
    const rows = data.monthly_trends
      .map((m) => `${m.pstng_month},${m.gen_mwh},${m.exp_mwh},${m.imp_mwh},${m.active_bills},${m.total_bills}`)
      .join("\n");
    const blob = new Blob([header + rows], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "solarsaathi_monthly_overview.csv";
    a.click();
    URL.revokeObjectURL(url);
    push("Exported monthly overview CSV.");
  };

  const axis = getChartAxis(dark);

  const readinessCard = (
    <Card className="p-5">
      <div className="mb-3 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 text-solar-teal" />
          <h3 className="text-[15px] font-semibold text-ink dark:text-white">System Status</h3>
        </div>
        <Button variant="tertiary" size="sm" onClick={() => onNavigate("admin")}>
          Details
        </Button>
      </div>
      {readiness && readiness.checks.length > 0 ? (
        <div className="space-y-2.5">
          {readiness.checks
            .filter((c) => ["train_data", "model_artifact", "sqlite_db", "ai_provider", "admin_auth"].includes(c.key))
            .map((c) => (
              <div key={c.key} className="flex items-center justify-between gap-2 border-b border-line/60 pb-2 last:border-0 last:pb-0 dark:border-dark-border">
                <div className="min-w-0">
                  <div className="truncate text-xs font-semibold text-ink dark:text-slate-100">{c.label}</div>
                  <div className="truncate text-[11px] text-ink-muted dark:text-slate-400">{c.detail}</div>
                </div>
                <ServiceStatusDot
                  status={c.status}
                  label={c.status === "available" ? "Available" : c.status === "warning" ? "Warning" : "Unavailable"}
                />
              </div>
            ))}
        </div>
      ) : (
        <p className="text-xs text-ink-secondary dark:text-slate-400">
          Readiness probe unavailable. Check that the FastAPI server is running.
        </p>
      )}
    </Card>
  );

  if (loading) {
    return (
      <div className="space-y-6">
        <PageHeader
          title="Command Centre"
          subtitle="A live view of rooftop solar intelligence, household potential and model performance."
        />
        <LoadingState label="Loading live SolarSaathi telemetry..." />
      </div>
    );
  }

  if (err && !data) {
    return (
      <div className="space-y-6">
        <PageHeader
          title="Command Centre"
          subtitle="A live view of rooftop solar intelligence, household potential and model performance."
          actions={<Button variant="secondary" size="sm" onClick={() => load(true)}><RefreshCw className="h-3.5 w-3.5" /> Retry</Button>}
        />
        <ErrorBanner message={err} onRetry={() => load(true)} />
        <div className="grid gap-5 lg:grid-cols-3">
          <div className="lg:col-span-2">
            <EmptyState
              title="Dataset or backend service unavailable"
              description="SolarSaathi never substitutes fabricated sample metrics. Ensure statement_5/ Parquet files and models/best_model.joblib exist locally, then restart the API."
              action={<Button onClick={() => onNavigate("admin")}>Open Admin &amp; Health</Button>}
            />
          </div>
          {readinessCard}
        </div>
      </div>
    );
  }

  if (!data) return null;
  const k = data.kpis;
  const chartData = data.monthly_trends.map((m) => ({ ...m, label: formatMonth(m.pstng_month) }));
  const distData = data.generation_distribution ?? [];
  const updatedStr = data.last_updated_utc
    ? new Date(data.last_updated_utc).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
    : null;

  return (
    <div className="space-y-6">
      <PageHeader
        title={t.nav.command}
        subtitle={t.command.subtitle}
        actions={
          <>
            {updatedStr && (
              <span className="hidden text-xs text-ink-muted sm:inline tabular-nums">
                Updated {updatedStr}
              </span>
            )}
            <Button variant="secondary" size="sm" loading={refreshing} onClick={() => load(true)}>
              <RefreshCw className="h-3.5 w-3.5" /> {t.common.refresh}
            </Button>
            <Button variant="secondary" size="sm" onClick={exportCsv}>
              <Download className="h-3.5 w-3.5" /> {t.common.exportCsv}
            </Button>
          </>
        }
      />

      {/* Featured Deep Navy Hero */}
      <section className="relative overflow-hidden rounded-2xl border border-navy-800 bg-navy-950 p-6 text-white sm:p-8">
        <div className="grid items-center gap-6 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-solar-amber/40 bg-solar-amber/10 px-3 py-1 text-[11px] font-semibold tracking-wide text-solar-yellow">
              <span className="h-1.5 w-1.5 rounded-full bg-solar-amber" />
              {t.hero.badge}
            </div>
            <h2 className="text-[26px] font-bold leading-[1.18] tracking-tight sm:text-[34px]">
              {t.hero.title}
            </h2>
            <p className="mt-3 max-w-xl text-sm leading-relaxed text-slate-300">
              {t.hero.subtitle}
            </p>
            <div className="mt-6 flex flex-wrap gap-3">
              <button
                onClick={() => onNavigate("advisor")}
                className="inline-flex h-11 items-center gap-2 rounded-[10px] bg-solar-amber px-5 text-sm font-semibold text-navy-950 transition-colors hover:bg-solar-yellow"
              >
                {t.hero.ctaPrimary} <ArrowRight className="h-4 w-4" />
              </button>
              <button
                onClick={() => onNavigate("ml", "performance")}
                className="inline-flex h-11 items-center gap-2 rounded-[10px] border border-white/20 bg-white/[0.06] px-5 text-sm font-semibold text-white transition-colors hover:bg-white/[0.12]"
              >
                {t.hero.ctaSecondary}
              </button>
            </div>
          </div>

          {/* Restrained Rooftop Energy-Flow Architectural SVG */}
          <div className="hidden lg:col-span-5 lg:flex lg:justify-end">
            <svg viewBox="0 0 360 190" className="w-full max-w-[360px]" aria-hidden="true">
              <defs>
                <linearGradient id="panelG" x1="0" y1="0" x2="1" y2="1">
                  <stop offset="0%" stopColor="#148A8A" stopOpacity="0.45" />
                  <stop offset="100%" stopColor="#102A43" stopOpacity="0.9" />
                </linearGradient>
              </defs>
              {/* Subtle sun glow */}
              <circle cx="290" cy="42" r="24" fill="#F5A623" fillOpacity="0.14" />
              <circle cx="290" cy="42" r="11" fill="#F5A623" fillOpacity="0.85" />
              {/* Rays */}
              <line x1="274" y1="54" x2="215" y2="88" stroke="#FFC857" strokeOpacity="0.45" strokeDasharray="4 4" />
              <line x1="286" y1="62" x2="245" y2="96" stroke="#FFC857" strokeOpacity="0.35" strokeDasharray="4 4" />
              {/* Rooftop House Outline */}
              <polygon points="80,108 185,62 290,108" fill="#1A3654" stroke="#334E68" strokeWidth="1.5" />
              <rect x="98" y="108" width="174" height="58" rx="3" fill="#102A43" stroke="#334E68" strokeWidth="1.5" />
              {/* Solar Array */}
              <polygon points="150,82 225,82 245,103 130,103" fill="url(#panelG)" stroke="#F5A623" strokeWidth="1.3" />
              <line x1="162" y1="82" x2="152" y2="103" stroke="#FFC857" strokeOpacity="0.35" />
              <line x1="187" y1="82" x2="187" y2="103" stroke="#FFC857" strokeOpacity="0.35" />
              <line x1="212" y1="82" x2="222" y2="103" stroke="#FFC857" strokeOpacity="0.35" />
              <line x1="140" y1="92" x2="235" y2="92" stroke="#FFC857" strokeOpacity="0.35" />
              {/* Energy flow nodes */}
              <rect x="28" y="122" width="52" height="32" rx="6" fill="#111C2E" stroke="#16865B" strokeWidth="1.2" />
              <text x="54" y="136" textAnchor="middle" fill="#94A3B8" fontSize="8">GRID</text>
              <text x="54" y="147" textAnchor="middle" fill="#3AB886" fontSize="8" fontWeight="700">NET MTR</text>
              <line x1="80" y1="138" x2="98" y2="138" stroke="#16865B" strokeWidth="1.8" strokeDasharray="3 2" />
              <rect x="148" y="126" width="74" height="24" rx="5" fill="#0B1F33" stroke="#148A8A" strokeWidth="1" />
              <text x="185" y="141" textAnchor="middle" fill="#E2E8F0" fontSize="8.5" fontWeight="600">
                P10–P90 FORECAST
              </text>
              {/* Baseline */}
              <line x1="18" y1="166" x2="340" y2="166" stroke="#334E68" strokeWidth="1" />
              <text x="340" y="180" textAnchor="end" fill="#94A3B8" fontSize="8.5">Odisha · 5 Utility Circles</text>
            </svg>
          </div>
        </div>
      </section>

      {/* 5 Aligned KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
        <StatCard
          label={t.command.kpiConsumers}
          value={formatNum(k.total_consumers)}
          sub={`${formatNum(k.total_records)} bills (train/val/test)`}
          icon={<Users className="h-4 w-4" />}
          accent="navy"
        />
        <StatCard
          label={t.command.kpiGen}
          value={`${formatNum(k.labeled_gen_mwh, 1)}`}
          sub={`MWh · ${formatNum(k.labeled_exp_mwh, 1)} MWh export`}
          icon={<Zap className="h-4 w-4" />}
          accent="green"
        />
        <StatCard
          label={t.command.kpiError}
          value={`${k.val_wape_pct.toFixed(2)}%`}
          sub={`CV ${k.cv_wape_pct.toFixed(2)}% · MAE ${k.val_mae.toFixed(2)} kWh`}
          icon={<TrendingDown className="h-4 w-4" />}
          accent="teal"
        />
        <StatCard
          label="Validation R²"
          value={k.val_r2.toFixed(3)}
          sub={`Floor ~${k.official_floor_wape_pct}% (duplicate keys)`}
          icon={<FlaskConical className="h-4 w-4" />}
          accent="amber"
        />
        <StatCard
          label={t.command.kpiReadiness}
          value={readiness?.ready ? t.common.available : t.common.warning}
          sub={`${k.model_version.toUpperCase()} · ${k.feature_count} features`}
          icon={<Activity className="h-4 w-4" />}
          accent={readiness?.ready ? "green" : "amber"}
        />
      </div>

      {/* Main 8/4 Charts Row */}
      <div className="grid gap-5 xl:grid-cols-12">
        <ChartCard
          className="xl:col-span-8"
          title={t.command.chartTrend}
          subtitle="Aggregate labeled splits (train + val, 936 solar consumers · Oct 2025 – Sep 2026)"
          badge={t.common.actualBadge}
          badgeVariant="actual"
        >
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData} margin={{ top: 8, right: 12, left: -8, bottom: 0 }}>
                <defs>
                  <linearGradient id="ssGenFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={CHART_COLORS.green} stopOpacity={0.22} />
                    <stop offset="95%" stopColor={CHART_COLORS.green} stopOpacity={0.02} />
                  </linearGradient>
                  <linearGradient id="ssExpFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={CHART_COLORS.teal} stopOpacity={0.2} />
                    <stop offset="95%" stopColor={CHART_COLORS.teal} stopOpacity={0.01} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke={axis.grid} vertical={false} />
                <XAxis dataKey="label" tick={{ fontSize: 11, fill: axis.tick }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 11, fill: axis.tick }} axisLine={false} tickLine={false} unit=" MWh" width={64} />
                <Tooltip contentStyle={tooltipStyle(dark)} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Area type="monotone" dataKey="gen_mwh" name="Actual Generation (MWh)" stroke={CHART_COLORS.green} strokeWidth={2.4} fill="url(#ssGenFill)" />
                <Area type="monotone" dataKey="exp_mwh" name="Grid Export (MWh)" stroke={CHART_COLORS.teal} strokeWidth={2} fill="url(#ssExpFill)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard
          className="xl:col-span-4"
          title={t.command.chartDist}
          subtitle={`${k.zero_gen_pct ?? 70.2}% of all rows are zero-gen (pre-rollout)`}
          badge={t.common.actualBadge}
          badgeVariant="actual"
        >
          <div className="h-72">
            {distData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={distData} margin={{ top: 8, right: 8, left: -16, bottom: 16 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke={axis.grid} vertical={false} />
                  <XAxis
                    dataKey="range_kwh"
                    tick={{ fontSize: 10, fill: axis.tick }}
                    angle={-25}
                    textAnchor="end"
                    interval={0}
                    axisLine={false}
                    tickLine={false}
                  />
                  <YAxis tick={{ fontSize: 11, fill: axis.tick }} axisLine={false} tickLine={false} />
                  <Tooltip contentStyle={tooltipStyle(dark)} />
                  <Bar dataKey="bills" name="Active Bills" fill={CHART_COLORS.navy} radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <EmptyState title="Distribution unavailable" description="Histogram loads from labeled Parquet splits." />
            )}
          </div>
        </ChartCard>
      </div>

      {/* Solar Intelligence + Honest System Status */}
      <div className="grid gap-5 lg:grid-cols-12">
        <div className="space-y-3 lg:col-span-8">
          <div className="flex items-center justify-between">
            <h3 className="text-[19px] font-semibold tracking-tight text-ink dark:text-white">{t.command.insightsTitle}</h3>
            <span className="text-xs text-ink-muted">Evidence-backed from live API calculations</span>
          </div>
          <div className="grid gap-3 md:grid-cols-3">
            {data.insights.map((ins, i) => {
              const target: PageId = i === 0 ? "discom" : i === 1 ? "ml" : "explainable";
              return (
                <Card
                  key={i}
                  interactive
                  onClick={() => onNavigate(target)}
                  className="flex flex-col justify-between p-4"
                >
                  <div>
                    <Badge variant={ins.badge === "ML Prediction" ? "ml" : ins.badge === "Actual Data" ? "actual" : "neutral"}>
                      {ins.badge}
                    </Badge>
                    <h4 className="mt-2.5 text-[13.5px] font-semibold text-ink dark:text-white">{ins.title}</h4>
                    <p className="mt-1.5 text-xs leading-relaxed text-ink-secondary dark:text-slate-400">{ins.detail}</p>
                  </div>
                  <div className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-solar-teal">
                    Open module <ArrowRight className="h-3.5 w-3.5" />
                  </div>
                </Card>
              );
            })}
          </div>

          {data.submission_status && (
            <Card className="flex flex-wrap items-center justify-between gap-4 bg-surface-secondary/50 px-5 py-3.5 dark:bg-dark-secondary/40">
              <div className="flex items-center gap-2 text-xs font-semibold text-ink dark:text-white">
                <CheckCircle2 className="h-4 w-4 text-solar-green" />
                Submission Export Ready (`outputs/TEAMID_S5_predictions.csv`)
              </div>
              <div className="flex flex-wrap gap-4 text-xs text-ink-secondary tabular-nums dark:text-slate-300">
                <span><strong>{formatNum(data.submission_status.rows)}</strong> / 1,732 keys</span>
                <span><strong>{data.submission_status.empty_dates}</strong> / 2 empty dates</span>
                <span>Range <strong>{data.submission_status.min_kwh}–{data.submission_status.max_kwh} kWh</strong></span>
                <button
                  onClick={() => onNavigate("ml", "explorer")}
                  className="font-semibold text-solar-teal hover:underline"
                >
                  Batch Scorer →
                </button>
              </div>
            </Card>
          )}
        </div>

        <div className="lg:col-span-4 space-y-4">
          {readinessCard}
          <Card className="p-4">
            <div className="mb-2 text-xs font-semibold uppercase tracking-wider text-ink-muted">Quick Modules</div>
            <div className="grid grid-cols-2 gap-2">
              {[
                { id: "discom" as PageId, label: "DISCOM View", icon: BarChart3 },
                { id: "explainable" as PageId, label: "Explainable ML", icon: FlaskConical },
                { id: "simulator" as PageId, label: "Simulator", icon: Activity },
                { id: "copilot" as PageId, label: "AI Copilot", icon: Users },
              ].map((m) => (
                <button
                  key={m.id}
                  onClick={() => onNavigate(m.id)}
                  className="flex items-center gap-2 rounded-lg border border-line bg-surface-secondary/40 px-3 py-2 text-xs font-medium text-ink transition-colors hover:border-solar-teal/50 hover:bg-white dark:border-dark-border dark:bg-dark-secondary dark:text-slate-200"
                >
                  <m.icon className="h-3.5 w-3.5 text-solar-teal" />
                  <span className="truncate">{m.label}</span>
                </button>
              ))}
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
