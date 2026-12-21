import React, { useEffect, useState } from "react";
import { Copy, Plus, RotateCcw, Save, Trash2 } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge, Button, Card, ChartCard, ErrorBanner, FormField, PageHeader, StatCard, useToast } from "../components/ui";
import { useLang } from "../context/LangContext";
import { api } from "../lib/api";
import { CHART_COLORS, getChartAxis, tooltipStyle } from "../lib/chartTheme";
import { formatINR } from "../lib/format";

interface ScenarioDraft {
  id: string;
  name: string;
  usage: number;
  capacity: number;
  tariffMode: "oerc_slabs" | "flat";
  flatRate: number;
  yieldVal: number;
  costVal: number;
}

const DEFAULT_SCENARIOS: ScenarioDraft[] = [
  { id: "s1", name: "Starter 2 kW", usage: 250, capacity: 2.0, tariffMode: "oerc_slabs", flatRate: 6.0, yieldVal: 120, costVal: 60000 },
  { id: "s2", name: "Sweet-Spot 3 kW", usage: 300, capacity: 3.0, tariffMode: "oerc_slabs", flatRate: 6.0, yieldVal: 120, costVal: 60000 },
  { id: "s3", name: "High-Usage 5 kW", usage: 500, capacity: 5.0, tariffMode: "oerc_slabs", flatRate: 6.0, yieldVal: 120, costVal: 60000 },
];

export default function WhatIfSimulator({ dark }: { dark: boolean }) {
  const { push } = useToast();
  const { t } = useLang();
  const [scenarios, setScenarios] = useState<ScenarioDraft[]>(DEFAULT_SCENARIOS);
  const [activeId, setActiveId] = useState("s2");
  const [results, setResults] = useState<Record<string, any>>({});
  const [sens, setSens] = useState<any>(null);
  const [savedList, setSavedList] = useState<any[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const active = scenarios.find((s) => s.id === activeId) ?? scenarios[0];

  const loadSaved = () => {
    api.simulatorScenariosList().then((r) => setSavedList(r.scenarios)).catch(() => {});
  };

  const evaluateAll = async (list: ScenarioDraft[]) => {
    setBusy(true);
    setErr(null);
    try {
      const nextRes: Record<string, any> = {};
      await Promise.all(
        list.map(async (sc) => {
          const r = await api.simulatorCompare({
            monthly_consumptions_kwh: [sc.usage],
            capacities_kw: [sc.capacity],
            tariff_mode: sc.tariffMode,
            tariff_inr_per_kwh: sc.flatRate,
            specific_yield_kwh_per_kw_month: sc.yieldVal,
            system_cost_inr_per_kw: sc.costVal,
          });
          if (r.scenarios?.[0]) nextRes[sc.id] = r.scenarios[0];
        })
      );
      setResults(nextRes);
      const act = list.find((s) => s.id === activeId) ?? list[0];
      const sr = await api.simulatorSensitivity({
        monthly_consumption_kwh: act.usage,
        capacity_kw: act.capacity,
        tariff_mode: act.tariffMode,
        tariff_inr_per_kwh: act.flatRate,
        specific_yield_kwh_per_kw_month: act.yieldVal,
        system_cost_inr_per_kw: act.costVal,
      });
      setSens(sr);
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    loadSaved();
    evaluateAll(scenarios);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const updateActive = (patch: Partial<ScenarioDraft>) => {
    setScenarios((prev) => prev.map((s) => (s.id === active.id ? { ...s, ...patch } : s)));
  };

  const addScenario = () => {
    const id = `s-${Date.now().toString(36)}`;
    const next = [...scenarios, { ...active, id, name: `Scenario ${scenarios.length + 1}` }];
    setScenarios(next);
    setActiveId(id);
  };

  const duplicateActive = () => {
    const id = `s-${Date.now().toString(36)}`;
    const next = [...scenarios, { ...active, id, name: `${active.name} (copy)` }];
    setScenarios(next);
    setActiveId(id);
  };

  const removeActive = () => {
    if (scenarios.length <= 1) return;
    const next = scenarios.filter((s) => s.id !== active.id);
    setScenarios(next);
    setActiveId(next[0].id);
  };

  const saveActiveToDb = async () => {
    const r = results[active.id];
    if (!r) return;
    try {
      await api.simulatorScenariosSave({ name: active.name, payload: { ...active }, result: r });
      loadSaved();
      push(`Saved scenario "${active.name}" to SQLite.`);
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const deleteSaved = async (id: number) => {
    await api.simulatorScenariosDelete(id).catch(() => {});
    loadSaved();
    push("Deleted saved scenario.");
  };

  const axis = getChartAxis(dark);
  const activeRes = results[active.id];
  const chartRows = scenarios
    .filter((s) => results[s.id])
    .map((s) => ({
      name: s.name,
      est_monthly_gen_kwh: results[s.id].est_monthly_gen_kwh,
      est_yearly_savings_inr: results[s.id].est_yearly_savings_inr,
      net_cost_inr: results[s.id].net_cost_inr,
      payback_years: results[s.id].payback_years ?? 0,
      coverage_pct: results[s.id].coverage_pct,
      central_subsidy_inr: results[s.id].central_subsidy_inr,
      co2_tonnes_yr: results[s.id].co2_tonnes_yr,
    }));

  return (
    <div className="space-y-6">
      <PageHeader
        title={t.simulator.title}
        subtitle={t.simulator.subtitle}
        badge={t.simulator.badge}
        badgeVariant="estimate"
        actions={
          <Button variant="secondary" size="sm" onClick={() => { setScenarios(DEFAULT_SCENARIOS); setActiveId("s2"); evaluateAll(DEFAULT_SCENARIOS); }}>
            <RotateCcw className="h-3.5 w-3.5" /> {t.simulator.resetAll}
          </Button>
        }
      />
      <div className="rounded-xl border border-solar-amber/35 bg-solar-amber/[0.08] px-4 py-2.5 text-xs text-[#7A4B05] dark:bg-solar-amber/10 dark:text-amber-100">
        {t.simulator.energyOnlyNote}
      </div>
      {err && <ErrorBanner message={err} />}

      <div className="grid gap-5 xl:grid-cols-12">
        {/* Left: Controls & Scenario Manager */}
        <div className="space-y-4 xl:col-span-4">
          <Card className="p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-[15px] font-semibold text-ink dark:text-white">{t.simulator.scenariosTitle} ({scenarios.length})</h3>
              <div className="flex gap-1">
                <Button variant="secondary" size="sm" onClick={addScenario} title="Add scenario"><Plus className="h-3.5 w-3.5" /></Button>
                <Button variant="secondary" size="sm" onClick={duplicateActive} title="Duplicate"><Copy className="h-3.5 w-3.5" /></Button>
                <Button variant="secondary" size="sm" disabled={scenarios.length <= 1} onClick={removeActive} title="Remove"><Trash2 className="h-3.5 w-3.5" /></Button>
              </div>
            </div>

            <div className="flex flex-wrap gap-1.5">
              {scenarios.map((s) => (
                <button
                  key={s.id}
                  onClick={() => setActiveId(s.id)}
                  className={`rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition-colors ${
                    s.id === active.id
                      ? "border-navy-900 bg-navy-900 text-white dark:border-solar-amber dark:bg-solar-amber dark:text-navy-950"
                      : "border-line text-ink-secondary hover:bg-surface-secondary dark:border-dark-border dark:text-slate-300"
                  }`}
                >
                  {s.name}
                </button>
              ))}
            </div>

            <FormField label={t.simulator.scenarioName}>
              <input
                value={active.name}
                onChange={(e) => updateActive({ name: e.target.value })}
                className="h-9 w-full rounded-lg border border-line bg-white px-3 text-xs text-ink dark:border-dark-border dark:bg-dark-secondary dark:text-white"
              />
            </FormField>

            <div className="space-y-3">
              <div>
                <div className="flex justify-between text-xs"><span className="font-semibold">{t.simulator.capacity}</span><span className="font-mono font-bold text-solar-green">{active.capacity.toFixed(1)} kW</span></div>
                <input type="range" min={1} max={10} step={0.5} value={active.capacity} onChange={(e) => updateActive({ capacity: Number(e.target.value) })} className="mt-1 w-full accent-solar-green" />
              </div>
              <div>
                <div className="flex justify-between text-xs"><span className="font-semibold">{t.simulator.monthlyUsage}</span><span className="font-mono font-bold">{active.usage} kWh</span></div>
                <input type="range" min={50} max={1500} step={25} value={active.usage} onChange={(e) => updateActive({ usage: Number(e.target.value) })} className="mt-1 w-full accent-solar-teal" />
              </div>
              <div>
                <div className="flex justify-between text-xs"><span className="font-semibold">{t.simulator.yieldAssumption}</span><span className="font-mono font-bold">{active.yieldVal} kWh/kWp/mo</span></div>
                <input type="range" min={80} max={160} step={5} value={active.yieldVal} onChange={(e) => updateActive({ yieldVal: Number(e.target.value) })} className="mt-1 w-full accent-solar-amber" />
              </div>
              <div>
                <div className="flex justify-between text-xs"><span className="font-semibold">{t.simulator.installedCost}</span><span className="font-mono font-bold">{formatINR(active.costVal)}/kW</span></div>
                <input type="range" min={40000} max={90000} step={2500} value={active.costVal} onChange={(e) => updateActive({ costVal: Number(e.target.value) })} className="mt-1 w-full accent-navy-900" />
              </div>
              <div className="grid grid-cols-2 gap-2.5">
                <FormField label={t.simulator.tariffMode}>
                  <select value={active.tariffMode} onChange={(e) => updateActive({ tariffMode: e.target.value as any })} className="h-9 w-full rounded-lg border border-line bg-white px-2 text-xs dark:border-dark-border dark:bg-dark-secondary dark:text-white">
                    <option value="oerc_slabs">OERC 4-Slab</option>
                    <option value="flat">Flat Rate</option>
                  </select>
                </FormField>
                {active.tariffMode === "flat" && (
                  <FormField label="Rate (₹/kWh)">
                    <input type="number" step={0.25} value={active.flatRate} onChange={(e) => updateActive({ flatRate: Number(e.target.value) })} className="h-9 w-full rounded-lg border border-line bg-white px-2 font-mono text-xs dark:border-dark-border dark:bg-dark-secondary dark:text-white" />
                  </FormField>
                )}
              </div>
            </div>

            <div className="flex gap-2 pt-1">
              <Button loading={busy} onClick={() => evaluateAll(scenarios)} className="flex-1">{t.simulator.compareAll}</Button>
              <Button variant="secondary" onClick={saveActiveToDb} disabled={!activeRes} title="Save active scenario to SQLite">
                <Save className="h-4 w-4" />
              </Button>
            </div>
          </Card>

          {/* Saved Scenarios (SQLite) */}
          <Card className="p-4">
            <div className="mb-2 flex items-center justify-between">
              <span className="text-xs font-semibold text-ink dark:text-white">{t.simulator.savedTitle} ({savedList.length})</span>
              <Badge variant="actual">Persistent</Badge>
            </div>
            {savedList.length === 0 ? (
              <p className="text-[11px] text-ink-muted">{t.simulator.savedEmpty}</p>
            ) : (
              <div className="max-h-44 space-y-1.5 overflow-y-auto">
                {savedList.map((sv) => (
                  <div key={sv.id} className="flex items-center justify-between rounded-lg border border-line px-2.5 py-2 text-xs dark:border-dark-border">
                    <div className="min-w-0">
                      <div className="truncate font-semibold text-ink dark:text-white">{sv.name}</div>
                      <div className="text-[10.5px] text-ink-muted">{formatINR(sv.result?.est_monthly_savings_inr || 0)}/mo</div>
                    </div>
                    <button onClick={() => deleteSaved(sv.id)} className="text-ink-muted hover:text-status-error"><Trash2 className="h-3.5 w-3.5" /></button>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>

        {/* Right: Results & Charts */}
        <div className="space-y-5 xl:col-span-8">
          {activeRes && (
            <div className="grid gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
              <StatCard label="Est. Monthly Gen" value={`${activeRes.est_monthly_gen_kwh}`} sub="kWh / month" accent="green" />
              <StatCard label="Annual Savings" value={formatINR(activeRes.est_yearly_savings_inr)} sub={`${activeRes.coverage_pct}% usage offset`} accent="teal" />
              <StatCard label="Net Cost" value={formatINR(activeRes.net_cost_inr)} sub={`CFA ${formatINR(activeRes.central_subsidy_inr)}`} accent="navy" />
              <StatCard label="Simple Payback" value={activeRes.payback_years ? `${activeRes.payback_years} yrs` : "—"} sub={`~${active.capacity * 100} sq ft roof`} accent="amber" />
            </div>
          )}

          <div className="grid gap-5 lg:grid-cols-2">
            <ChartCard title={t.simulator.annualSavingsChart} badge={t.common.estimateBadge} badgeVariant="estimate">
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartRows}>
                    <CartesianGrid strokeDasharray="3 3" stroke={axis.grid} vertical={false} />
                    <XAxis dataKey="name" tick={{ fontSize: 10.5, fill: axis.tick }} />
                    <YAxis tick={{ fontSize: 11, fill: axis.tick }} />
                    <Tooltip contentStyle={tooltipStyle(dark)} />
                    <Bar dataKey="est_yearly_savings_inr" name="Yearly Savings (₹)" fill={CHART_COLORS.green} radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>

            <ChartCard title={t.simulator.paybackChart} badge={t.common.estimateBadge} badgeVariant="estimate">
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartRows}>
                    <CartesianGrid strokeDasharray="3 3" stroke={axis.grid} vertical={false} />
                    <XAxis dataKey="name" tick={{ fontSize: 10.5, fill: axis.tick }} />
                    <YAxis tick={{ fontSize: 11, fill: axis.tick }} unit=" y" />
                    <Tooltip contentStyle={tooltipStyle(dark)} />
                    <Bar dataKey="payback_years" name="Payback (yrs)" fill={CHART_COLORS.amber} radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>
          </div>

          {sens && (
            <ChartCard title={`${t.simulator.sensitivityTitle} (${active.name})`} subtitle={`Base payback: ${sens.base_payback_years} yrs`} badge="Sensitivity" badgeVariant="estimate">
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={sens.factors} layout="vertical" margin={{ left: 32, right: 16 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke={axis.grid} horizontal={false} />
                    <XAxis type="number" unit=" yrs" tick={{ fontSize: 11, fill: axis.tick }} />
                    <YAxis type="category" dataKey="factor" width={150} tick={{ fontSize: 11, fill: axis.tick }} />
                    <Tooltip contentStyle={tooltipStyle(dark)} />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Bar dataKey="low_pb" name="Favorable Shift" fill={CHART_COLORS.green} radius={[0, 3, 3, 0]} />
                    <Bar dataKey="high_pb" name="Unfavorable Shift" fill={CHART_COLORS.amber} radius={[0, 3, 3, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>
          )}

          <Card className="overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-[13px]">
                <thead className="bg-surface-secondary/70 text-[11px] uppercase tracking-wider text-ink-secondary dark:bg-dark-secondary dark:text-slate-300">
                  <tr>
                    <th className="px-4 py-3">Scenario</th><th>Gen/mo</th><th>Offset</th><th>Savings/yr</th><th>CFA</th><th>Net Cost</th><th>Payback</th><th>CO₂/yr</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line font-mono tabular-nums dark:divide-dark-border">
                  {chartRows.map((r) => (
                    <tr key={r.name}>
                      <td className="px-4 py-2.5 font-sans text-xs font-semibold text-ink dark:text-white">{r.name}</td>
                      <td className="text-xs">{r.est_monthly_gen_kwh}</td><td className="text-xs">{r.coverage_pct}%</td>
                      <td className="text-xs text-solar-green">{formatINR(r.est_yearly_savings_inr)}</td>
                      <td className="text-xs">{formatINR(r.central_subsidy_inr)}</td>
                      <td className="text-xs">{formatINR(r.net_cost_inr)}</td>
                      <td className="text-xs">{r.payback_years} yrs</td>
                      <td className="text-xs">{r.co2_tonnes_yr} t</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
