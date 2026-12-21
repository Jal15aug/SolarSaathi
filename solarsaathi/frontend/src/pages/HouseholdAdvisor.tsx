import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  FileDown,
  Home,
  Info,
  MessageSquare,
  Printer,
  SlidersHorizontal,
  Sun,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ReferenceLine,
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
  FormField,
  PageHeader,
  StatCard,
  Tabs,
  useToast,
} from "../components/ui";
import { useDemo } from "../context/DemoContext";
import { useLang } from "../context/LangContext";
import { api } from "../lib/api";
import { CHART_COLORS, getChartAxis, tooltipStyle } from "../lib/chartTheme";
import { formatINR, formatNum } from "../lib/format";
import type { PageId } from "../lib/i18n";
import type { AdvisorResult } from "../lib/types";

const CIRCLES = [
  "Bhubaneswar (Circle I)",
  "Bhubaneswar (Circle II)",
  "Cuttack",
  "Paradeep",
  "Dhenkanal",
  "Other Odisha Location",
];

const STEPS = [
  { num: 1, title: "Household Details", short: "Details" },
  { num: 2, title: "Electricity Usage", short: "Usage" },
  { num: 3, title: "Rooftop Assessment", short: "Rooftop" },
  { num: 4, title: "Solar Preferences", short: "Preferences" },
  { num: 5, title: "Your Recommendation", short: "Results" },
] as const;

const SHADING_FACTOR: Record<string, number> = {
  None: 1.0,
  Partial: 0.85,
  Heavy: 0.65,
};

// Inverse OERC FY 2026-27 LT domestic energy charge estimate (excludes fixed charges/duty/rebates)
function estimateKwhFromOercBill(billInr: number): number {
  const b = Math.max(0, billInr);
  if (b <= 145) return Math.round(b / 2.9);
  if (b <= 850) return Math.round(50 + (b - 145) / 4.7);
  if (b <= 1990) return Math.round(200 + (b - 850) / 5.7);
  return Math.round(400 + (b - 1990) / 6.1);
}

const INPUT_CLS =
  "h-10 w-full rounded-[10px] border border-line bg-white px-3 text-sm text-ink transition-colors focus:border-solar-teal focus:outline-none dark:border-dark-border dark:bg-dark-secondary dark:text-white";

export default function HouseholdAdvisor({
  result,
  onResultChange,
  onNavigate,
  dark,
}: {
  result: AdvisorResult | null;
  onResultChange: (r: AdvisorResult) => void;
  onNavigate: (id: PageId) => void;
  dark: boolean;
}) {
  const { push } = useToast();
  const { t } = useLang();
  const { demoMode, demoBundle } = useDemo();
  const [step, setStep] = useState<number>(result ? 5 : 1);
  const [maxReached, setMaxReached] = useState<number>(result ? 5 : 1);
  const [householdLabel, setHouseholdLabel] = useState("");
  const [usageMode, setUsageMode] = useState<"kwh" | "bill" | "both">("kwh");
  const [monthlyBillInr, setMonthlyBillInr] = useState<number>(1420);
  const [areaUnit, setAreaUnit] = useState<"sqft" | "sqm">("sqft");
  const [areaValue, setAreaValue] = useState<number>(350);
  const [roofType, setRoofType] = useState<"RCC Flat" | "Metal Sheet" | "Sloped Tile">("RCC Flat");
  const [orientation, setOrientation] = useState<"South" | "East-West" | "North / Mixed">("South");
  const [shading, setShading] = useState<"None" | "Partial" | "Heavy">("None");
  const [budgetInr, setBudgetInr] = useState<number>(150000);
  const [goal, setGoal] = useState<"reduce_bill" | "max_gen" | "budget">("reduce_bill");
  const [batteryPref, setBatteryPref] = useState<"on_grid" | "hybrid">("on_grid");
  const [showWhy, setShowWhy] = useState(false);
  const [resultTab, setResultTab] = useState<"seasonal" | "slabs" | "lifecycle" | "subsidy">("seasonal");
  const [peer, setPeer] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [stepErr, setStepErr] = useState<string | null>(null);

  const [sanctionedLoadKw, setSanctionedLoadKw] = useState<string>("");
  const [form, setForm] = useState({
    location_circle: "Bhubaneswar (Circle I)",
    consumer_category: "Residential",
    tariff_mode: "oerc_slabs",
    tariff_inr_per_kwh: 6.0,
    monthly_consumption_kwh: 300,
    capacity_kw: 3.0,
    specific_yield_kwh_per_kw_month: 120,
    system_cost_inr_per_kw: 60000,
    export_tariff_inr_per_kwh: 0.0,
    degradation_pct_per_year: 0.5,
    tariff_escalation_pct_per_year: 0.0,
    loan_interest_pct: 7.0,
    loan_tenure_years: 5,
  });

  const grossSqft = areaUnit === "sqft" ? areaValue : Math.round(areaValue * 10.7639);
  const usableSqft = Math.round(grossSqft * SHADING_FACTOR[shading]);
  const roofMaxKw = Math.max(0.5, Math.round((usableSqft / 100) * 10) / 10);

  const effectiveUsageKwh =
    usageMode === "bill"
      ? form.tariff_mode === "oerc_slabs" && form.consumer_category === "Residential"
        ? estimateKwhFromOercBill(monthlyBillInr)
        : Math.max(10, Math.round(monthlyBillInr / Math.max(1, form.tariff_inr_per_kwh)))
      : form.monthly_consumption_kwh;

  useEffect(() => {
    api.peerBenchmark(form.location_circle).then(setPeer).catch(() => setPeer(null));
  }, [form.location_circle]);

  const buildPayload = () => {
    const parsedLoad = Number(sanctionedLoadKw);
    return {
      ...form,
      monthly_consumption_kwh: Math.max(10, effectiveUsageKwh),
      rooftop_area_sqft: Math.max(50, usableSqft),
      ...(sanctionedLoadKw.trim() && parsedLoad > 0 ? { sanctioned_load_kw: parsedLoad } : {}),
    };
  };

  const runEstimate = async () => {
    setLoading(true);
    setErr(null);
    try {
      const r = await api.calculateAdvisor(buildPayload());
      onResultChange(r);
      setStep(5);
      setMaxReached(5);
      push("Solar recommendation updated from verified backend engine.");
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setLoading(false);
    }
  };

  const validateAndNext = () => {
    setStepErr(null);
    if (step === 2) {
      if (usageMode === "bill" && monthlyBillInr < 100) {
        setStepErr(t.advisor.valErrBill);
        return;
      }
      if (usageMode !== "bill" && (form.monthly_consumption_kwh < 10 || form.monthly_consumption_kwh > 20000)) {
        setStepErr(t.advisor.valErrUsage);
        return;
      }
      if (form.tariff_mode === "flat" && form.tariff_inr_per_kwh <= 0) {
        setStepErr(t.advisor.valErrRate);
        return;
      }
    }
    if (step === 3 && grossSqft < 50) {
      setStepErr(t.advisor.valErrRoof);
      return;
    }
    if (step === 4) {
      runEstimate();
      return;
    }
    const nxt = step + 1;
    setStep(nxt);
    setMaxReached((m) => Math.max(m, nxt));
  };

  const saveReport = async () => {
    try {
      const rep = await api.reportsGenerate({
        report_type: "household",
        title: householdLabel ? `${householdLabel} — Solar Estimate (${form.capacity_kw.toFixed(1)} kW)` : "",
        advisor_payload: buildPayload(),
      });
      push(`Saved Report #${rep.id} to SQLite.`);
      const blob = await api.downloadBlob(`/reports/${rep.id}/download`);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `solarsaathi_report_${rep.id}.html`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const axis = getChartAxis(dark);
  const out = result?.outputs;
  const roof = result?.rooftop_analysis;
  const threeOptions = result
    ? (() => {
        const sorted = [...result.scenarios].sort((a, b) => a["Capacity (kW)"] - b["Capacity (kW)"]);
        const recIdx = Math.max(
          0,
          sorted.findIndex((s) => s["Capacity (kW)"] >= form.capacity_kw)
        );
        const smaller = sorted[Math.max(0, recIdx - 1)];
        const rec = sorted[recIdx];
        const larger = sorted[Math.min(sorted.length - 1, recIdx + 1)];
        return [
          { label: "Smaller Option", row: smaller, active: false },
          { label: "Recommended", row: rec, active: true },
          { label: "Larger Option", row: larger, active: false },
        ];
      })()
    : [];

  return (
    <div className="space-y-6">
      <PageHeader
        title={t.advisor.title}
        subtitle={t.advisor.subtitle}
        badge={t.common.estimateBadge}
        badgeVariant="estimate"
        actions={
          <span className="text-xs font-medium text-ink-secondary dark:text-slate-400">
            {t.advisor.stepOf} {step} / 5 · {Math.round((step / 5) * 100)}% {t.advisor.complete}
          </span>
        }
      />

      {/* Estimate Disclaimer Banner */}
      <div className="flex items-start gap-2.5 rounded-xl border border-solar-amber/35 bg-solar-amber/[0.08] px-4 py-3 text-xs text-[#7A4B05] dark:bg-solar-amber/10 dark:text-amber-100">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#B4700C] dark:text-solar-yellow" />
        <span>{t.advisor.disclaimer}</span>
      </div>

      {demoMode && demoBundle?.sample_households?.length > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-solar-amber/50 bg-solar-amber/15 px-4 py-3 text-xs text-[#6B4405] dark:text-amber-100">
          <span className="font-semibold">SYNTHETIC DEMO SAMPLES (isolated — never saved to real user records):</span>
          <div className="flex flex-wrap gap-2">
            {demoBundle.sample_households.map((h: any) => (
              <Button
                key={h.id}
                variant="secondary"
                size="sm"
                onClick={() => {
                  setHouseholdLabel(h.label);
                  setForm((f) => ({ ...f, ...h.payload }));
                  if (h.payload.sanctioned_load_kw) setSanctionedLoadKw(String(h.payload.sanctioned_load_kw));
                  if (h.payload.rooftop_area_sqft) { setAreaUnit("sqft"); setAreaValue(h.payload.rooftop_area_sqft); }
                  onResultChange(h.result);
                  setStep(5);
                  setMaxReached(5);
                  push(`Loaded ${h.label}`);
                }}
              >
                {h.id === "demo-bbsr-3kw" ? "BBSR 3 kW Demo" : "Cuttack 4 kW Demo"}
              </Button>
            ))}
          </div>
        </div>
      )}

      {/* 5-Step Guided Stepper */}
      <Card className="p-3 sm:p-4">
        <div className="grid grid-cols-5 gap-1.5 sm:gap-2">
          {STEPS.map((s, idx) => {
            const done = s.num < step || (s.num <= maxReached && s.num !== step);
            const active = s.num === step;
            const clickable = s.num <= maxReached;
            return (
              <button
                key={s.num}
                disabled={!clickable}
                onClick={() => clickable && setStep(s.num)}
                className={`flex flex-col items-center gap-1.5 rounded-xl px-2 py-2.5 text-center transition-colors sm:flex-row sm:text-left ${
                  active
                    ? "bg-navy-900 text-white dark:bg-solar-amber dark:text-navy-950"
                    : done
                    ? "bg-solar-green/10 text-solar-green hover:bg-solar-green/15 dark:text-emerald-300"
                    : "text-ink-muted"
                } ${clickable ? "cursor-pointer" : "cursor-not-allowed opacity-60"}`}
              >
                <span
                  className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-[11px] font-bold ${
                    active
                      ? "bg-solar-amber text-navy-950 dark:bg-navy-950 dark:text-solar-amber"
                      : done
                      ? "bg-solar-green text-white"
                      : "bg-surface-secondary text-ink-muted dark:bg-dark-secondary"
                  }`}
                >
                  {done && !active ? <Check className="h-3.5 w-3.5" /> : s.num}
                </span>
                <span className="hidden truncate text-xs font-semibold md:inline">{t.advisor.steps[idx]}</span>
                <span className="truncate text-[10px] font-semibold md:hidden">{t.advisor.stepsShort[idx]}</span>
              </button>
            );
          })}
        </div>
      </Card>

      {err && <ErrorBanner message={err} />}
      {stepErr && <ErrorBanner message={stepErr} />}

      {/* STEPS 1–4 */}
      {step < 5 && (
        <Card className="p-6 sm:p-8">
          {step === 1 && (
            <div className="mx-auto max-w-2xl space-y-5">
              <div>
                <h2 className="text-xl font-semibold text-ink dark:text-white">{t.advisor.s1Title}</h2>
                <p className="mt-1 text-sm text-ink-secondary dark:text-slate-400">{t.advisor.s1Desc}</p>
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                <FormField label={t.advisor.circleLabel} required>
                  <select
                    value={form.location_circle}
                    onChange={(e) => setForm({ ...form, location_circle: e.target.value })}
                    className={INPUT_CLS}
                  >
                    {CIRCLES.map((c) => (
                      <option key={c}>{c}</option>
                    ))}
                  </select>
                </FormField>
                <FormField label={t.advisor.categoryLabel} required>
                  <select
                    value={form.consumer_category}
                    onChange={(e) => setForm({ ...form, consumer_category: e.target.value })}
                    className={INPUT_CLS}
                  >
                    <option value="Residential">{t.advisor.residentialOpt}</option>
                    <option value="Commercial / Other">{t.advisor.commercialOpt}</option>
                  </select>
                </FormField>
              </div>
              <FormField label={t.advisor.householdLabel} hint="Optional — used on saved report">
                <input
                  value={householdLabel}
                  onChange={(e) => setHouseholdLabel(e.target.value)}
                  placeholder="e.g., Nayapalli Home or Rooftop East"
                  className={INPUT_CLS}
                />
              </FormField>
              <div className="rounded-xl border border-line bg-surface-secondary/50 p-3.5 text-xs text-ink-secondary dark:border-dark-border dark:bg-dark-secondary/50 dark:text-slate-300">
                <strong className="text-ink dark:text-white">Honest note:</strong> SolarSaathi does not invent district-specific solar irradiance values. The circle selection loads real observed active-bill medians (unnormalized) alongside your editable specific yield assumption.
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="mx-auto max-w-2xl space-y-5">
              <div>
                <h2 className="text-xl font-semibold text-ink dark:text-white">{t.advisor.s2Title}</h2>
                <p className="mt-1 text-sm text-ink-secondary dark:text-slate-400">{t.advisor.s2Desc}</p>
              </div>
              <Tabs
                items={[
                  { id: "kwh", label: t.advisor.tabUnits },
                  { id: "bill", label: t.advisor.tabBill },
                  { id: "both", label: t.advisor.tabBoth },
                ]}
                active={usageMode}
                onChange={setUsageMode}
              />
              <div className="grid gap-4 sm:grid-cols-2">
                {(usageMode === "kwh" || usageMode === "both") && (
                  <FormField label={t.advisor.usageLabel} hint="kWh / month" required>
                    <input
                      type="number"
                      min={10}
                      max={20000}
                      value={form.monthly_consumption_kwh}
                      onChange={(e) => setForm({ ...form, monthly_consumption_kwh: Number(e.target.value) })}
                      className={`${INPUT_CLS} font-mono tabular-nums`}
                    />
                  </FormField>
                )}
                {(usageMode === "bill" || usageMode === "both") && (
                  <FormField label={t.advisor.billLabel} hint="₹ / month" required>
                    <input
                      type="number"
                      min={100}
                      value={monthlyBillInr}
                      onChange={(e) => setMonthlyBillInr(Number(e.target.value))}
                      className={`${INPUT_CLS} font-mono tabular-nums`}
                    />
                  </FormField>
                )}
                <FormField label={t.advisor.tariffModeLabel} required>
                  <select
                    value={form.tariff_mode}
                    onChange={(e) => setForm({ ...form, tariff_mode: e.target.value })}
                    className={INPUT_CLS}
                  >
                    <option value="oerc_slabs">{t.advisor.oercOpt}</option>
                    <option value="flat">{t.advisor.flatOpt}</option>
                  </select>
                </FormField>
                <FormField label={t.advisor.sanctionedLoadLabel} hint="kW (e.g. 2 or 3)">
                  <input
                    type="number"
                    min={0.5}
                    max={100}
                    step={0.5}
                    value={sanctionedLoadKw}
                    placeholder="Optional"
                    onChange={(e) => setSanctionedLoadKw(e.target.value)}
                    className={`${INPUT_CLS} font-mono tabular-nums`}
                  />
                </FormField>
                {form.tariff_mode === "flat" && (
                  <FormField label={t.advisor.flatRateLabel} hint="₹ / kWh" required>
                    <input
                      type="number"
                      step={0.25}
                      min={0.5}
                      value={form.tariff_inr_per_kwh}
                      onChange={(e) => setForm({ ...form, tariff_inr_per_kwh: Number(e.target.value) })}
                      className={`${INPUT_CLS} font-mono tabular-nums`}
                    />
                  </FormField>
                )}
              </div>
              {usageMode === "bill" && (
                <div className="rounded-xl border border-solar-teal/30 bg-solar-teal/[0.06] p-3.5 text-xs text-ink dark:text-slate-200">
                  Estimated energy usage from ₹{formatNum(monthlyBillInr)} bill:{" "}
                  <strong className="font-mono">{effectiveUsageKwh} kWh/month</strong> (computed via inverse tariff energy slabs).
                </div>
              )}
              <div className="rounded-xl border border-line bg-surface-secondary/50 p-3.5 text-xs text-ink-secondary dark:border-dark-border dark:bg-dark-secondary/50 dark:text-slate-300">
                {t.advisor.billNote}
              </div>
            </div>
          )}

          {step === 3 && (
            <div className="mx-auto max-w-2xl space-y-5">
              <div>
                <h2 className="text-xl font-semibold text-ink dark:text-white">Rooftop Assessment</h2>
                <p className="mt-1 text-sm text-ink-secondary dark:text-slate-400">
                  Usable shadow-free area determines technical capacity (~100 sq ft / kW rule of thumb).
                </p>
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                <FormField label="Available Roof Area" required>
                  <div className="flex gap-2">
                    <input
                      type="number"
                      min={10}
                      value={areaValue}
                      onChange={(e) => setAreaValue(Number(e.target.value))}
                      className={`${INPUT_CLS} font-mono tabular-nums`}
                    />
                    <select
                      value={areaUnit}
                      onChange={(e) => setAreaUnit(e.target.value as "sqft" | "sqm")}
                      className="h-10 rounded-[10px] border border-line bg-surface-secondary px-2.5 text-xs font-semibold text-ink dark:border-dark-border dark:bg-dark-secondary dark:text-white"
                    >
                      <option value="sqft">sq ft</option>
                      <option value="sqm">sq m</option>
                    </select>
                  </div>
                </FormField>
                <FormField label="Roof Type">
                  <select value={roofType} onChange={(e) => setRoofType(e.target.value as any)} className={INPUT_CLS}>
                    <option>RCC Flat</option>
                    <option>Metal Sheet</option>
                    <option>Sloped Tile</option>
                  </select>
                </FormField>
              </div>

              <div>
                <div className="mb-2 text-xs font-semibold text-ink dark:text-slate-200">Shading Condition</div>
                <div className="grid gap-3 sm:grid-cols-3">
                  {(["None", "Partial", "Heavy"] as const).map((s) => (
                    <button
                      key={s}
                      onClick={() => setShading(s)}
                      className={`rounded-xl border p-3.5 text-left transition-colors ${
                        shading === s
                          ? "border-solar-teal bg-solar-teal/[0.08]"
                          : "border-line bg-white hover:bg-surface-secondary/50 dark:border-dark-border dark:bg-dark-secondary/40"
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <Sun className={`h-4 w-4 ${s === "None" ? "text-solar-amber" : s === "Partial" ? "text-[#C27B13]" : "text-ink-muted"}`} />
                        <span className="font-mono text-[11px] font-semibold text-solar-teal">{Math.round(SHADING_FACTOR[s] * 100)}% usable</span>
                      </div>
                      <div className="mt-2 text-xs font-semibold text-ink dark:text-white">{s} Shading</div>
                      <div className="text-[11px] text-ink-secondary dark:text-slate-400">
                        {s === "None" ? "Open sky most of day" : s === "Partial" ? "Parapet / tank shadow" : "Adjacent trees/buildings"}
                      </div>
                    </button>
                  ))}
                </div>
              </div>

              <FormField label="Orientation">
                <select value={orientation} onChange={(e) => setOrientation(e.target.value as any)} className={INPUT_CLS}>
                  <option value="South">South-facing (preferred in India)</option>
                  <option value="East-West">East–West split</option>
                  <option value="North / Mixed">North / Mixed (lower tilt yield)</option>
                </select>
              </FormField>

              <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-line bg-surface-secondary/50 px-4 py-3 text-xs dark:border-dark-border dark:bg-dark-secondary/50">
                <span>
                  Usable shadow-free estimate: <strong className="font-mono">{formatNum(usableSqft)} sq ft</strong> (from {formatNum(grossSqft)} sq ft gross)
                </span>
                <Badge variant="ml">Est. Roof Max ~{roofMaxKw} kW</Badge>
              </div>
            </div>
          )}

          {step === 4 && (
            <div className="mx-auto max-w-2xl space-y-5">
              <div>
                <h2 className="text-xl font-semibold text-ink dark:text-white">Solar Preferences</h2>
                <p className="mt-1 text-sm text-ink-secondary dark:text-slate-400">
                  Tune capacity, budget, and goal. We flag clearly if a preference exceeds usable roof space.
                </p>
              </div>
              <div className="space-y-1.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-ink dark:text-slate-200">Proposed Solar System Capacity</span>
                  <span className="font-mono text-sm font-bold text-solar-green">{form.capacity_kw.toFixed(1)} kW</span>
                </div>
                <input
                  type="range"
                  min={1}
                  max={10}
                  step={0.5}
                  value={form.capacity_kw}
                  onChange={(e) => setForm({ ...form, capacity_kw: Number(e.target.value) })}
                  className="w-full accent-solar-green"
                />
                <div className="flex justify-between text-[11px] text-ink-muted">
                  <span>1 kW</span><span>3 kW (CFA Cap)</span><span>10 kW</span>
                </div>
                {form.capacity_kw > roofMaxKw && (
                  <p className="flex items-center gap-1.5 text-xs font-medium text-[#9A6008] dark:text-solar-yellow">
                    <AlertTriangle className="h-3.5 w-3.5" /> Exceeds estimated usable roof max (~{roofMaxKw} kW).
                  </p>
                )}
              </div>

              <div className="grid gap-4 sm:grid-cols-3">
                <FormField label="Primary Goal">
                  <select value={goal} onChange={(e) => setGoal(e.target.value as any)} className={INPUT_CLS}>
                    <option value="reduce_bill">Reduce Monthly Bill</option>
                    <option value="max_gen">Maximise Generation</option>
                    <option value="budget">Stay Within Budget</option>
                  </select>
                </FormField>
                <FormField label="Indicative Budget" hint="₹ net">
                  <input
                    type="number"
                    step={5000}
                    min={20000}
                    value={budgetInr}
                    onChange={(e) => setBudgetInr(Number(e.target.value))}
                    className={`${INPUT_CLS} font-mono tabular-nums`}
                  />
                </FormField>
                <FormField label="System Type">
                  <select value={batteryPref} onChange={(e) => setBatteryPref(e.target.value as any)} className={INPUT_CLS}>
                    <option value="on_grid">On-Grid (Net Metered)</option>
                    <option value="hybrid">Hybrid (Battery Note)</option>
                  </select>
                </FormField>
              </div>
              {batteryPref === "hybrid" && (
                <p className="rounded-xl border border-line bg-surface-secondary/50 px-3.5 py-2.5 text-xs text-ink-secondary dark:border-dark-border dark:text-slate-300">
                  Cost estimates below reflect standard on-grid net-metered systems. Add vendor battery quotes separately when comparing hybrid options.
                </p>
              )}

              <details className="rounded-xl border border-line bg-surface-secondary/40 p-4 dark:border-dark-border dark:bg-dark-secondary/40">
                <summary className="cursor-pointer text-xs font-semibold text-ink dark:text-slate-200">
                  Advanced Engineering &amp; Loan Assumptions (Editable)
                </summary>
                <div className="mt-3 grid gap-3 sm:grid-cols-3">
                  <FormField label="Yield" hint="kWh/kWp/mo">
                    <input type="number" value={form.specific_yield_kwh_per_kw_month} onChange={(e) => setForm({ ...form, specific_yield_kwh_per_kw_month: Number(e.target.value) })} className={`${INPUT_CLS} font-mono text-xs`} />
                  </FormField>
                  <FormField label="Installed Cost" hint="₹/kW">
                    <input type="number" step={2500} value={form.system_cost_inr_per_kw} onChange={(e) => setForm({ ...form, system_cost_inr_per_kw: Number(e.target.value) })} className={`${INPUT_CLS} font-mono text-xs`} />
                  </FormField>
                  <FormField label="Export Rate" hint="₹/kWh excess">
                    <input type="number" step={0.25} min={0} value={form.export_tariff_inr_per_kwh} onChange={(e) => setForm({ ...form, export_tariff_inr_per_kwh: Number(e.target.value) })} className={`${INPUT_CLS} font-mono text-xs`} />
                  </FormField>
                  <FormField label="Degradation" hint="%/yr">
                    <input type="number" step={0.1} value={form.degradation_pct_per_year} onChange={(e) => setForm({ ...form, degradation_pct_per_year: Number(e.target.value) })} className={`${INPUT_CLS} font-mono text-xs`} />
                  </FormField>
                  <FormField label="Tariff Escalation" hint="%/yr">
                    <input type="number" step={0.5} value={form.tariff_escalation_pct_per_year} onChange={(e) => setForm({ ...form, tariff_escalation_pct_per_year: Number(e.target.value) })} className={`${INPUT_CLS} font-mono text-xs`} />
                  </FormField>
                  <FormField label="Loan Rate / Tenure" hint="% · yrs">
                    <div className="flex gap-1.5">
                      <input type="number" step={0.25} value={form.loan_interest_pct} onChange={(e) => setForm({ ...form, loan_interest_pct: Number(e.target.value) })} className={`${INPUT_CLS} font-mono text-xs`} />
                      <input type="number" min={1} max={15} value={form.loan_tenure_years} onChange={(e) => setForm({ ...form, loan_tenure_years: Number(e.target.value) })} className={`${INPUT_CLS} w-16 font-mono text-xs`} />
                    </div>
                  </FormField>
                </div>
              </details>
            </div>
          )}

          {/* Step Footer Controls */}
          <div className="mx-auto mt-8 flex max-w-2xl items-center justify-between border-t border-line pt-5 dark:border-dark-border">
            <Button
              variant="secondary"
              disabled={step === 1}
              onClick={() => { setStepErr(null); setStep((s) => Math.max(1, s - 1)); }}
            >
              <ArrowLeft className="h-4 w-4" /> {t.common.back}
            </Button>
            <Button loading={loading} onClick={validateAndNext}>
              {step === 4 ? t.advisor.generateBtn : t.common.next} <ArrowRight className="h-4 w-4" />
            </Button>
          </div>
        </Card>
      )}

      {/* STEP 5: RESULTS */}
      {step === 5 && out && roof && result && (
        <div className="space-y-5">
          {roof.roof_constrained && (
            <div className="flex items-start gap-2.5 rounded-xl border border-solar-amber/40 bg-solar-amber/10 p-4 text-xs text-[#7A4B05] dark:text-amber-100">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>
                <strong>Roof constraint:</strong> Proposed <strong>{form.capacity_kw.toFixed(1)} kW</strong> needs ~
                {formatNum(roof.required_sqft_for_proposed)} sq ft, above your usable estimate of {formatNum(roof.available_sqft)} sq ft (~{roof.roof_max_kw} kW max).
              </span>
            </div>
          )}

          {/* Main Recommendation Hero Card */}
          <div className="grid gap-5 lg:grid-cols-12">
            <div className="overflow-hidden rounded-2xl border border-navy-800 bg-navy-950 p-6 text-white shadow-card lg:col-span-7">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-solar-yellow">
                    {householdLabel || `${form.location_circle} · ${roofType} · ${orientation}`}
                  </div>
                  <div className="mt-1.5 flex items-baseline gap-2.5">
                    <span className="text-4xl font-bold tabular-nums">{form.capacity_kw.toFixed(1)} kW</span>
                    <span className="text-xs text-slate-300">
                      (~{Math.ceil((form.capacity_kw * 1000) / 540)} panels @ 540 Wp)
                    </span>
                  </div>
                  <p className="mt-1.5 text-xs text-slate-300">
                    Usage-matched size: ~{roof.usage_recommended_kw} kW · Roof max: ~{roof.roof_max_kw} kW · Budget: {formatINR(budgetInr)}
                  </p>
                </div>
                <Home className="h-10 w-10 text-solar-amber/80" />
              </div>
              <div className="mt-6 grid grid-cols-3 gap-3 border-t border-white/10 pt-4">
                <div>
                  <div className="text-[11px] text-slate-400">Est. Monthly Gen</div>
                  <div className="mt-0.5 text-lg font-bold tabular-nums">{formatNum(out.est_monthly_gen_kwh, 0)} kWh</div>
                </div>
                <div>
                  <div className="text-[11px] text-slate-400">Est. Annual Gen</div>
                  <div className="mt-0.5 text-lg font-bold tabular-nums">{formatNum(out.est_yearly_gen_kwh)} kWh</div>
                </div>
                <div>
                  <div className="text-[11px] text-slate-400">Consumption Offset</div>
                  <div className="mt-0.5 text-lg font-bold text-solar-yellow tabular-nums">{out.bill_coverage_pct}%</div>
                </div>
              </div>
            </div>

            {/* Financial & Transparent Bill Breakdown */}
            <Card className="p-6 lg:col-span-5">
              <div className="mb-3 flex items-center justify-between gap-2">
                <h3 className="text-[15px] font-semibold text-ink dark:text-white">{t.advisor.finTitle}</h3>
                <Badge variant={result.policy_status === "verified_policy" ? "actual" : "warning"}>
                  {result.policy_status === "verified_policy" ? "Policy Registry" : result.policy_status ?? "Illustrative"}
                </Badge>
              </div>
              {result.policy_warnings && result.policy_warnings.length > 0 && (
                <div className="mb-3 rounded-lg border border-status-error/30 bg-status-error/[0.06] px-3 py-2 text-[11px] text-status-error dark:text-red-300">
                  <strong>{t.advisor.policyAlert}:</strong> {result.policy_warnings.join(" ")}
                </div>
              )}
              <div className="space-y-2 text-[13px]">
                <div className="flex justify-between"><span className="text-ink-secondary dark:text-slate-400">{t.advisor.grossCost}</span><span className="font-mono font-medium tabular-nums">{formatINR(out.gross_system_cost_inr)}</span></div>
                <div className="flex justify-between"><span className="text-ink-secondary dark:text-slate-400">{t.advisor.cfaSubsidy}</span><span className="font-mono font-semibold text-solar-green tabular-nums">− {formatINR(out.central_subsidy_inr)}</span></div>
                <div className="flex justify-between border-t border-line pt-2 font-semibold dark:border-dark-border"><span>{t.advisor.netCost}</span><span className="font-mono tabular-nums">{formatINR(out.net_system_cost_inr)}</span></div>
                <div className="flex justify-between"><span className="text-ink-secondary dark:text-slate-400">{t.advisor.monthlySavings}</span><span className="font-mono font-semibold text-solar-green tabular-nums">{formatINR(out.est_monthly_savings_inr)}</span></div>
                <div className="flex justify-between"><span className="text-ink-secondary dark:text-slate-400">{t.advisor.yearlySavings}</span><span className="font-mono tabular-nums">{formatINR(out.est_yearly_savings_inr)}</span></div>
                <div className="flex justify-between"><span className="text-ink-secondary dark:text-slate-400">{t.advisor.payback}</span><span className="font-mono font-bold text-navy-900 tabular-nums dark:text-solar-yellow">{out.payback_years ? `${out.payback_years} yrs` : "—"}</span></div>
              </div>
              <div className="mt-4 space-y-2 rounded-xl bg-surface-secondary/70 p-3 dark:bg-dark-secondary">
                <div className="flex justify-between text-[11px] font-semibold">
                  <span>{t.advisor.energyBillLabel}</span>
                  <span className="tabular-nums">{formatINR(out.bill_before_inr)} → {formatINR(out.bill_after_inr)}</span>
                </div>
                <div className="space-y-1">
                  <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700">
                    <div className="h-full bg-navy-900 dark:bg-slate-400" style={{ width: "100%" }} />
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700">
                    <div
                      className="h-full bg-solar-green"
                      style={{ width: `${Math.min(100, out.bill_before_inr > 0 ? (out.bill_after_inr / out.bill_before_inr) * 100 : 0)}%` }}
                    />
                  </div>
                </div>
                <div className="space-y-1 border-t border-line pt-2 text-[11px] text-ink-secondary dark:border-dark-border dark:text-slate-300">
                  <div className="flex justify-between gap-2">
                    <span>{t.advisor.fixedChargeLabel}:</span>
                    <span className="font-mono font-semibold">
                      {result.bill_breakdown?.fixed_charge_before_inr != null
                        ? `${formatINR(result.bill_breakdown.fixed_charge_before_inr)}/mo`
                        : "Excluded (load unset)"}
                    </span>
                  </div>
                  <div><strong>{t.advisor.dutyLabel}:</strong> Excluded</div>
                  <div><strong>{t.advisor.rebatesLabel}:</strong> Excluded (conservative basis)</div>
                  <div className="pt-0.5 text-[10.5px] font-semibold text-[#9A6008] dark:text-solar-yellow">
                    {t.advisor.energyOnlyNote}
                  </div>
                </div>
              </div>
            </Card>
          </div>

          {/* Action Toolbar */}
          <div className="flex flex-wrap items-center gap-2 no-print">
            <Button variant="secondary" size="sm" onClick={() => setStep(1)}><ArrowLeft className="h-3.5 w-3.5" /> {t.advisor.editBtn}</Button>
            <Button variant="secondary" size="sm" onClick={() => onNavigate("simulator")}><SlidersHorizontal className="h-3.5 w-3.5" /> {t.advisor.simBtn}</Button>
            <Button variant="secondary" size="sm" onClick={saveReport}><FileDown className="h-3.5 w-3.5" /> {t.advisor.reportBtn}</Button>
            <Button variant="secondary" size="sm" onClick={() => window.print()}><Printer className="h-3.5 w-3.5" /> {t.common.print}</Button>
            <Button size="sm" onClick={() => onNavigate("copilot")}><MessageSquare className="h-3.5 w-3.5" /> {t.advisor.askAiBtn}</Button>
          </div>

          {/* Solar Adoption Navigator Entry CTA */}
          <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-solar-teal/35 bg-solar-teal/[0.08] p-5 shadow-card dark:bg-solar-teal/15 no-print">
            <div>
              <h3 className="text-[15px] font-bold text-ink dark:text-white">{t.advisor.journeyCtaTitle}</h3>
              <p className="mt-0.5 text-xs text-ink-secondary dark:text-slate-300">{t.advisor.journeyCtaDesc}</p>
            </div>
            <Button onClick={() => onNavigate("navigator")}>
              {t.advisor.journeyCtaBtn} <ArrowRight className="h-4 w-4" />
            </Button>
          </div>

          {/* Smaller / Recommended / Larger Table */}
          <Card className="overflow-hidden">
            <div className="border-b border-line px-5 py-3.5 dark:border-dark-border">
              <h3 className="text-[15px] font-semibold text-ink dark:text-white">System Sizing Alternatives</h3>
              <p className="text-xs text-ink-secondary dark:text-slate-400">Same tariff &amp; cost assumptions across all three options</p>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-[13px]">
                <thead className="bg-surface-secondary/70 text-[11px] font-semibold uppercase tracking-wider text-ink-secondary dark:bg-dark-secondary dark:text-slate-300">
                  <tr>
                    <th className="px-5 py-3">Parameter</th>
                    {threeOptions.map((o) => (
                      <th key={o.label} className={`px-4 py-3 ${o.active ? "text-solar-green dark:text-emerald-300" : ""}`}>
                        {o.label}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-line tabular-nums dark:divide-dark-border">
                  <tr><td className="px-5 py-2.5 font-medium">Capacity</td>{threeOptions.map((o) => <td key={o.label} className="px-4 py-2.5 font-mono font-semibold">{o.row["Capacity (kW)"].toFixed(1)} kW</td>)}</tr>
                  <tr><td className="px-5 py-2.5 font-medium">Est. Generation / mo</td>{threeOptions.map((o) => <td key={o.label} className="px-4 py-2.5 font-mono">{formatNum(o.row["Est. Gen (kWh/mo)"], 0)} kWh</td>)}</tr>
                  <tr><td className="px-5 py-2.5 font-medium">Net Cost After CFA</td>{threeOptions.map((o) => <td key={o.label} className="px-4 py-2.5 font-mono">{formatINR(o.row["Net Cost (₹)"])}</td>)}</tr>
                  <tr><td className="px-5 py-2.5 font-medium">Est. Monthly Savings</td>{threeOptions.map((o) => <td key={o.label} className="px-4 py-2.5 font-mono text-solar-green">{formatINR(o.row["Monthly Savings (₹)"])}</td>)}</tr>
                  <tr><td className="px-5 py-2.5 font-medium">Simple Payback</td>{threeOptions.map((o) => <td key={o.label} className="px-4 py-2.5 font-mono">{o.row["Payback (yrs)"] ?? "—"} yrs</td>)}</tr>
                </tbody>
              </table>
            </div>
          </Card>

          {/* Circle Peer Benchmark */}
          {peer && (
            <Card className="p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="text-xs font-semibold text-ink dark:text-white">Real Circle Peer Benchmark · {peer.circle_label}</div>
                  <div className="text-[11px] text-ink-secondary dark:text-slate-400">{peer.note}</div>
                </div>
                <Badge variant="actual">{peer.active_bills} active bills · {peer.unique_consumers} accounts</Badge>
              </div>
              <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4 tabular-nums">
                {[["25th Pct", `${peer.p25_kwh} kWh/mo`], ["Peer Median", `${peer.median_kwh} kWh/mo`], ["75th Pct", `${peer.p75_kwh} kWh/mo`], ["Peer Mean", `${peer.mean_kwh} kWh/mo`]].map(([lbl, val], idx) => (
                  <div key={lbl} className={`rounded-lg border px-3 py-2 ${idx === 1 ? "border-solar-green/35 bg-solar-green/[0.06]" : "border-line bg-surface-secondary/40 dark:border-dark-border dark:bg-dark-secondary"}`}>
                    <div className="text-[10px] font-semibold uppercase text-ink-muted">{lbl}</div>
                    <div className="font-mono text-sm font-bold text-ink dark:text-white">{val}</div>
                  </div>
                ))}
              </div>
            </Card>
          )}

          {/* Detailed Charts Tabs */}
          <Tabs
            items={[
              { id: "seasonal", label: t.advisor.tabSeasonal },
              { id: "slabs", label: t.advisor.tabSlabs },
              { id: "lifecycle", label: t.advisor.tabLifecycle },
              { id: "subsidy", label: t.advisor.tabSubsidy },
            ]}
            active={resultTab}
            onChange={setResultTab}
          />

          {resultTab === "seasonal" && (
            <ChartCard title="Estimated Monthly Generation vs Usage" badge="Estimate" badgeVariant="estimate">
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart data={result.monthly_profile}>
                    <CartesianGrid strokeDasharray="3 3" stroke={axis.grid} vertical={false} />
                    <XAxis dataKey="month" tick={{ fontSize: 11, fill: axis.tick }} />
                    <YAxis tick={{ fontSize: 11, fill: axis.tick }} unit=" kWh" width={64} />
                    <Tooltip contentStyle={tooltipStyle(dark)} />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Bar dataKey="est_generation_kwh" name="Est. Generation (kWh)" fill={CHART_COLORS.green} radius={[4, 4, 0, 0]} />
                    <Line dataKey="consumption_kwh" name="Monthly Usage (kWh)" stroke={CHART_COLORS.navy} strokeWidth={2.2} strokeDasharray="5 4" dot={false} />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>
          )}

          {resultTab === "slabs" && (
            <ChartCard title="OERC FY 2026–27 4-Slab Progressive Energy Charge" subtitle={String(result.inputs.tariff_label)} badge="Policy Registry" badgeVariant="actual">
              {result.slab_comparison.length > 0 ? (
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={result.slab_comparison}>
                      <CartesianGrid strokeDasharray="3 3" stroke={axis.grid} vertical={false} />
                      <XAxis dataKey="slab" tick={{ fontSize: 11, fill: axis.tick }} />
                      <YAxis tick={{ fontSize: 11, fill: axis.tick }} unit=" ₹" width={58} />
                      <Tooltip contentStyle={tooltipStyle(dark)} />
                      <Legend wrapperStyle={{ fontSize: 12 }} />
                      <Bar dataKey="before_inr" name="Before Solar (₹)" fill={CHART_COLORS.navy} radius={[4, 4, 0, 0]} />
                      <Bar dataKey="after_inr" name="After Solar (₹)" fill={CHART_COLORS.green} radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <p className="text-xs text-ink-secondary">Switch to Residential + OERC 4-Slab mode to view progressive slab breakdowns.</p>
              )}
            </ChartCard>
          )}

          {resultTab === "lifecycle" && (
            <div className="space-y-4">
              <ChartCard title="25-Year Cumulative Savings vs Net System Cost" subtitle={`Net 25-yr profit: ${formatINR(out.lifetime_net_profit_25y_inr)} · CO₂ avoided: ${out.lifetime_co2_tonnes} t`} badge="Estimate" badgeVariant="estimate">
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={result.cashflow_25y}>
                      <CartesianGrid strokeDasharray="3 3" stroke={axis.grid} vertical={false} />
                      <XAxis dataKey="year" tick={{ fontSize: 11, fill: axis.tick }} />
                      <YAxis tick={{ fontSize: 11, fill: axis.tick }} />
                      <Tooltip contentStyle={tooltipStyle(dark)} />
                      <Area type="monotone" dataKey="cumulative_savings_inr" name="Cumulative Savings (₹)" stroke={CHART_COLORS.green} fill={CHART_COLORS.green} fillOpacity={0.16} strokeWidth={2.3} />
                      <ReferenceLine y={out.net_system_cost_inr} stroke={CHART_COLORS.error} strokeDasharray="5 4" label={{ value: "Net Cost", fontSize: 11, fill: CHART_COLORS.error }} />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </ChartCard>
              <div className="grid gap-4 sm:grid-cols-3">
                <StatCard label="Loan Principal" value={formatINR(out.net_system_cost_inr)} sub={`${form.loan_interest_pct}% · ${form.loan_tenure_years} yrs`} />
                <StatCard label="Est. Monthly EMI" value={formatINR(out.monthly_emi_inr)} sub="Reducing balance estimate" accent="amber" />
                <StatCard label="Savings − EMI" value={formatINR(out.net_monthly_during_loan_inr)} sub="During loan tenure" accent={out.net_monthly_during_loan_inr >= 0 ? "green" : "amber"} />
              </div>
            </div>
          )}

          {resultTab === "subsidy" && (
            <Card className="p-5">
              <div className="mb-3 flex items-center justify-between">
                <h3 className="text-[15px] font-semibold text-ink dark:text-white">{result.subsidy_info.scheme}</h3>
                <Badge variant="actual"><CheckCircle2 className="h-3 w-3" /> Verified CFA</Badge>
              </div>
              <div className="grid gap-3 sm:grid-cols-3">
                {result.subsidy_info.slabs.map((s) => (
                  <div key={s.capacity} className="rounded-xl border border-solar-green/30 bg-solar-green/[0.06] p-4">
                    <div className="text-xs text-ink-secondary dark:text-slate-300">{s.capacity}</div>
                    <div className="mt-1 font-mono text-xl font-bold text-solar-green tabular-nums">{formatINR(s.cfa_inr)}</div>
                  </div>
                ))}
              </div>
              <p className="mt-3 rounded-xl border border-solar-amber/35 bg-solar-amber/[0.08] p-3 text-xs text-[#7A4B05] dark:text-amber-100">
                {result.subsidy_info.state_topup_note}
              </p>
            </Card>
          )}

          {/* Expandable Rationale */}
          <Card className="overflow-hidden">
            <button
              onClick={() => setShowWhy((v) => !v)}
              className="flex w-full items-center justify-between px-5 py-4 text-left hover:bg-surface-secondary/40 dark:hover:bg-dark-secondary/40"
            >
              <span className="text-sm font-semibold text-ink dark:text-white">{t.advisor.whyHeading}</span>
              {showWhy ? <ChevronUp className="h-4 w-4 text-ink-muted" /> : <ChevronDown className="h-4 w-4 text-ink-muted" />}
            </button>
            {showWhy && (
              <div className="border-t border-line p-5 text-[13px] text-ink-secondary space-y-2 dark:border-dark-border dark:text-slate-300">
                <p><strong className="text-ink dark:text-white">Rationale:</strong> {result.explanation.why_recommended}</p>
                <p><strong className="text-ink dark:text-white">Roof feasibility:</strong> {roofType}, {orientation}, {shading} shading → ~{formatNum(usableSqft)} sq ft usable (~{roofMaxKw} kW max).</p>
                <div>
                  <strong className="text-ink dark:text-white">Assumptions:</strong>
                  <ul className="mt-1 list-disc space-y-1 pl-5 text-xs">
                    {result.explanation.assumptions.map((a, i) => <li key={i}>{a}</li>)}
                  </ul>
                </div>
                <div>
                  <strong className="text-ink dark:text-white">Limitations:</strong>
                  <ul className="mt-1 list-disc space-y-1 pl-5 text-xs">
                    {result.explanation.limitations.map((l, i) => <li key={i}>{l}</li>)}
                  </ul>
                </div>
              </div>
            )}
          </Card>
        </div>
      )}
    </div>
  );
}
