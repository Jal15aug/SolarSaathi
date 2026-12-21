import React, { useEffect, useState } from "react";
import { Copy, Download, FilePlus2, FileSpreadsheet, FileText, Printer } from "lucide-react";
import { Badge, Button, Card, EmptyState, ErrorBanner, FormField, PageHeader, useToast } from "../components/ui";
import { useLang } from "../context/LangContext";
import { api } from "../lib/api";
import type { AdvisorResult } from "../lib/types";

type RepType = "household" | "readiness" | "scenario" | "model" | "discom" | "prediction";

export default function ReportGenerator({ advisorResult }: { advisorResult: AdvisorResult | null }) {
  const { push } = useToast();
  const { t } = useLang();
  const [reports, setReports] = useState<any[]>([]);
  const [selectedType, setSelectedType] = useState<RepType>("household");
  const [customTitle, setCustomTitle] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const load = () => {
    api.reportsList().then((r) => setReports(r.reports)).catch((e) => setErr(e.message));
  };
  useEffect(load, []);

  const generate = async () => {
    setBusy(true);
    setErr(null);
    try {
      const payload: Record<string, unknown> = { report_type: selectedType, title: customTitle.trim() };
      if (selectedType === "household") {
        payload.advisor_payload = advisorResult
          ? {
              monthly_consumption_kwh: advisorResult.inputs.monthly_consumption_kwh,
              tariff_mode: advisorResult.inputs.tariff_mode,
              tariff_inr_per_kwh: advisorResult.inputs.tariff_inr_per_kwh,
              location_circle: advisorResult.inputs.location_circle,
              consumer_category: advisorResult.inputs.consumer_category,
              rooftop_area_sqft: advisorResult.rooftop_analysis.available_sqft,
              capacity_kw: advisorResult.inputs.capacity_kw,
              specific_yield_kwh_per_kw_month: advisorResult.inputs.specific_yield_kwh_per_kw_month,
              system_cost_inr_per_kw: advisorResult.inputs.system_cost_inr_per_kw,
              export_tariff_inr_per_kwh: advisorResult.inputs.export_tariff_inr_per_kwh,
              degradation_pct_per_year: advisorResult.inputs.degradation_pct_per_year,
              tariff_escalation_pct_per_year: advisorResult.inputs.tariff_escalation_pct_per_year,
              loan_interest_pct: advisorResult.inputs.loan_interest_pct,
              loan_tenure_years: advisorResult.inputs.loan_tenure_years,
            }
          : { monthly_consumption_kwh: 300, tariff_mode: "oerc_slabs", rooftop_area_sqft: 350, capacity_kw: 3.0 };
      } else if (selectedType === "scenario") {
        const comp = await api.simulatorCompare({ monthly_consumptions_kwh: [250, 350], capacities_kw: [2, 3, 5] });
        payload.scenario_payload = comp;
      } else if (selectedType === "prediction") {
        payload.prediction_payload = { tot_imp_units_kwh: 250, tot_exp_units_kwh: 140, bill_load: 2.0, sanc_load: 3.0, sol_inst_pack: 3.0, mru_type: "LTSOL" };
      }
      const created = await api.reportsGenerate(payload);
      setCustomTitle("");
      load();
      push(`Generated Report #${created.id}.`);
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  const downloadFile = async (path: string, filename: string) => {
    try {
      const blob = await api.downloadBlob(path);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const CATEGORIES: Array<{ id: RepType; title: string; desc: string }> = [
    { id: "household", title: t.reports.cats.household.title, desc: t.reports.cats.household.desc },
    { id: "readiness", title: t.reports.cats.readiness.title, desc: t.reports.cats.readiness.desc },
    { id: "scenario", title: t.reports.cats.scenario.title, desc: t.reports.cats.scenario.desc },
    { id: "model", title: t.reports.cats.model.title, desc: t.reports.cats.model.desc },
    { id: "discom", title: t.reports.cats.discom.title, desc: t.reports.cats.discom.desc },
    { id: "prediction", title: t.reports.cats.prediction.title, desc: t.reports.cats.prediction.desc },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title={t.reports.title}
        subtitle={t.reports.subtitle}
        badge="SQLite Persisted"
        badgeVariant="actual"
      />
      {err && <ErrorBanner message={err} />}

      <div className="grid gap-5 lg:grid-cols-12">
        {/* Category Selector */}
        <div className="grid gap-3 sm:grid-cols-2 lg:col-span-8 lg:grid-cols-3">
          {CATEGORIES.map((c) => {
            const act = selectedType === c.id;
            return (
              <Card
                key={c.id}
                interactive
                onClick={() => setSelectedType(c.id)}
                className={`p-4 ${act ? "border-solar-teal bg-solar-teal/[0.06] ring-1 ring-solar-teal/40" : ""}`}
              >
                <FileText className={`h-5 w-5 ${act ? "text-solar-teal" : "text-ink-muted"}`} />
                <h3 className="mt-2 text-sm font-semibold text-ink dark:text-white">{c.title}</h3>
                <p className="mt-1 text-xs text-ink-secondary dark:text-slate-400">{c.desc}</p>
              </Card>
            );
          })}
        </div>

        {/* Report Config & Preview */}
        <Card className="space-y-4 p-5 lg:col-span-4">
          <h3 className="text-[15px] font-semibold text-ink dark:text-white">{t.reports.configureTitle}</h3>
          <FormField label={t.reports.customTitleLabel} hint="Optional">
            <input
              value={customTitle}
              onChange={(e) => setCustomTitle(e.target.value)}
              placeholder={`e.g. Q4 ${selectedType} briefing`}
              className="h-10 w-full rounded-[10px] border border-line bg-white px-3 text-xs text-ink focus:border-solar-teal focus:outline-none dark:border-dark-border dark:bg-dark-secondary dark:text-white"
            />
          </FormField>
          <div className="rounded-xl border border-line bg-surface-secondary/50 p-3 text-xs text-ink-secondary dark:border-dark-border dark:bg-dark-secondary/40">
            {t.reports.includedNote}
          </div>
          <Button loading={busy} onClick={generate} className="w-full">
            <FilePlus2 className="h-4 w-4" /> {t.reports.generateBtn}
          </Button>
        </Card>
      </div>

      {reports.length === 0 ? (
        <EmptyState title={t.reports.emptyTitle} description={t.reports.emptyDesc} />
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[13px]">
              <thead className="bg-surface-secondary/70 text-[11px] uppercase tracking-wider text-ink-secondary dark:bg-dark-secondary dark:text-slate-300">
                <tr><th className="px-4 py-3">ID</th><th>Type</th><th>Title</th><th>Created (UTC)</th><th className="px-4">Exports</th></tr>
              </thead>
              <tbody className="divide-y divide-line dark:divide-dark-border">
                {reports.map((r) => (
                  <tr key={r.id} className="hover:bg-surface-secondary/40 dark:hover:bg-dark-secondary/40">
                    <td className="px-4 py-2.5 font-mono text-xs">#{r.id}</td>
                    <td><Badge variant="ml">{r.report_type}</Badge></td>
                    <td className="text-xs font-semibold text-ink dark:text-white">{r.title}</td>
                    <td className="font-mono text-xs text-ink-muted">{r.created_at.slice(0, 19).replace("T", " ")}</td>
                    <td className="px-4">
                      <div className="flex flex-wrap items-center gap-3 text-xs font-semibold">
                        <button onClick={() => downloadFile(`/reports/${r.id}/download`, `solarsaathi_report_${r.id}.html`)} className="inline-flex items-center gap-1 text-solar-green hover:underline">
                          <Download className="h-3.5 w-3.5" /> HTML
                        </button>
                        <button onClick={() => downloadFile(`/reports/${r.id}/csv`, `solarsaathi_report_${r.id}.csv`)} className="inline-flex items-center gap-1 text-solar-teal hover:underline">
                          <FileSpreadsheet className="h-3.5 w-3.5" /> CSV
                        </button>
                        <button onClick={() => downloadFile(`/reports/${r.id}/download`, `solarsaathi_report_${r.id}.html`)} className="inline-flex items-center gap-1 text-ink-secondary hover:text-ink dark:text-slate-300">
                          <Printer className="h-3.5 w-3.5" /> Print
                        </button>
                        <button
                          onClick={() => { navigator.clipboard?.writeText(`${r.title} (${r.report_type}) — Generated ${r.created_at}`); push("Copied report summary."); }}
                          className="inline-flex items-center gap-1 text-ink-secondary hover:text-ink dark:text-slate-300"
                        >
                          <Copy className="h-3.5 w-3.5" /> Copy
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
