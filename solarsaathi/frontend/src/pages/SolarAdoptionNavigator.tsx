import React, { useEffect, useState } from "react";
import {
  ArrowRight,
  CheckCircle2,
  ClipboardCheck,
  ExternalLink,
  FileDown,
  Info,
  RotateCcw,
  Save,
} from "lucide-react";
import {
  Badge,
  Button,
  Card,
  ErrorBanner,
  LoadingState,
  PageHeader,
  StatCard,
  useToast,
} from "../components/ui";
import { useDemo } from "../context/DemoContext";
import { api } from "../lib/api";
import { I18N, type Lang, type PageId } from "../lib/i18n";
import type { AdvisorResult } from "../lib/types";

export default function SolarAdoptionNavigator({
  advisorResult,
  onNavigate,
  lang,
}: {
  advisorResult: AdvisorResult | null;
  onNavigate: (id: PageId) => void;
  lang: Lang;
}) {
  const t = I18N[lang];
  const { push } = useToast();
  const { demoMode, demoBundle } = useDemo();
  const [journey, setJourney] = useState<any>(null);
  const [activeStageId, setActiveStageId] = useState("stage-1");
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const load = () => {
    setErr(null);
    api.adoptionGet().then(setJourney).catch((e) => setErr(e.message));
  };
  useEffect(load, []);

  const persist = async (nextStages: any[], nextAssessment?: any) => {
    setSaving(true);
    setErr(null);
    try {
      const updated = await api.adoptionSave({
        stages: nextStages,
        assessment: nextAssessment ?? journey?.assessment ?? (advisorResult ? {
          capacity_kw: advisorResult.inputs.capacity_kw,
          monthly_consumption_kwh: advisorResult.inputs.monthly_consumption_kwh,
          location_circle: advisorResult.inputs.location_circle,
          net_system_cost_inr: advisorResult.outputs.net_system_cost_inr,
          central_subsidy_inr: advisorResult.outputs.central_subsidy_inr,
        } : null),
      });
      setJourney(updated);
      push(t.navigator.savedToast);
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setSaving(false);
    }
  };

  const toggleTask = (stageId: string, taskId: string) => {
    if (!journey) return;
    const next = journey.stages.map((s: any) =>
      s.id === stageId
        ? { ...s, updated_at: new Date().toISOString(), tasks: { ...s.tasks, [taskId]: !s.tasks[taskId] } }
        : s
    );
    setJourney({ ...journey, stages: next });
  };

  const updateNote = (stageId: string, notes: string) => {
    if (!journey) return;
    const next = journey.stages.map((s: any) =>
      s.id === stageId ? { ...s, notes, updated_at: new Date().toISOString() } : s
    );
    setJourney({ ...journey, stages: next });
  };

  const exportReadinessReport = async () => {
    try {
      const rep = await api.reportsGenerate({ report_type: "readiness" });
      push(`Saved Readiness Report #${rep.id}.`);
      const blob = await api.downloadBlob(`/reports/${rep.id}/download`);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `solarsaathi_readiness_${rep.id}.html`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const resetAll = async () => {
    try {
      const r = await api.adoptionReset();
      setJourney(r);
      push(t.navigator.resetToast);
    } catch (e: any) {
      setErr(e.message);
    }
  };

  if (err && !journey && !demoMode) return <ErrorBanner message={err} onRetry={load} />;
  if (!journey && !demoMode) return <LoadingState label={t.common.loading} />;

  const isDemoView = Boolean(demoMode && demoBundle?.sample_adoption_journey);
  const activeJourney = isDemoView ? demoBundle.sample_adoption_journey : journey;
  const rd = activeJourney.readiness;
  const activeTmpl = activeJourney.templates.find((x: any) => x.id === activeStageId) ?? activeJourney.templates[0];
  const activeState = activeJourney.stages.find((x: any) => x.id === activeStageId) ?? { tasks: {}, notes: "" };

  return (
    <div className="space-y-6">
      <PageHeader
        title={t.navigator.title}
        subtitle={t.navigator.subtitle}
        badge={isDemoView ? "SYNTHETIC DEMO (Read-Only)" : t.navigator.badge}
        badgeVariant={isDemoView ? "estimate" : "actual"}
        actions={
          <>
            <Button variant="secondary" size="sm" disabled={isDemoView} onClick={exportReadinessReport}>
              <FileDown className="h-3.5 w-3.5" /> {t.navigator.readinessReportBtn}
            </Button>
            <Button variant="secondary" size="sm" disabled={isDemoView} onClick={resetAll}>
              <RotateCcw className="h-3.5 w-3.5" /> {t.navigator.resetChecklist}
            </Button>
            <Button size="sm" loading={saving} disabled={isDemoView} onClick={() => persist(journey.stages)}>
              <Save className="h-3.5 w-3.5" /> {t.navigator.saveProgress}
            </Button>
          </>
        }
      />

      {err && !isDemoView && <ErrorBanner message={err} />}

      <div className="flex items-start gap-2.5 rounded-xl border border-solar-amber/35 bg-solar-amber/[0.08] px-4 py-3 text-xs text-[#7A4B05] dark:bg-solar-amber/10 dark:text-amber-100">
        <Info className="mt-0.5 h-4 w-4 shrink-0" />
        <span>
          <strong>{t.navigator.readinessTitle}:</strong> {t.navigator.readinessDisclaimer} {activeJourney.limitation}
        </span>
      </div>

      {/* Readiness Completion KPI Row */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label={t.navigator.readinessTitle} value={`${rd.overall_pct}%`} sub={`${rd.completed_tasks} / ${rd.total_tasks}`} icon={<ClipboardCheck className="h-4 w-4" />} accent="green" />
        <StatCard label={t.navigator.completedStages} value={`${rd.completed_stages} / ${rd.total_stages}`} sub={isDemoView ? "SYNTHETIC DEMO" : t.navigator.tagUserRecorded} accent="teal" />
        <StatCard label={t.navigator.linkedSystem} value={isDemoView ? `${activeJourney.assessment?.capacity_kw} kW` : advisorResult ? `${advisorResult.inputs.capacity_kw} kW` : activeJourney.assessment?.capacity_kw ? `${activeJourney.assessment.capacity_kw} kW` : "—"} sub={isDemoView ? String(activeJourney.assessment?.location_circle) : advisorResult ? String(advisorResult.inputs.location_circle) : t.navigator.reviewAdvisor} accent="navy" />
        <StatCard label={t.navigator.lastSaved} value={isDemoView ? "Read-Only" : activeJourney.updated_at ? activeJourney.updated_at.slice(0, 10) : t.navigator.unsaved} sub={isDemoView ? "Real user rows untouched" : t.navigator.tagUserRecorded} accent="amber" />
      </div>

      {/* Recommended Next Action */}
      <Card className="flex flex-wrap items-center justify-between gap-3 border-solar-teal/30 bg-solar-teal/[0.05] px-5 py-3.5">
        <div className="text-xs">
          <div className="font-semibold uppercase tracking-wider text-solar-teal">{t.navigator.nextAction}</div>
          <div className="mt-0.5 font-medium text-ink dark:text-white">{rd.next_recommended_action}</div>
        </div>
        <Button variant="secondary" size="sm" onClick={() => onNavigate("advisor")}>
          Review Advisor <ArrowRight className="h-3.5 w-3.5" />
        </Button>
      </Card>

      {/* 6-Stage Interactive Grid + Active Checklist */}
      <div className="grid gap-5 lg:grid-cols-12">
        <div className="space-y-2 lg:col-span-4">
          {rd.areas.map((a: any) => {
            const act = a.id === activeStageId;
            return (
              <button
                key={a.id}
                onClick={() => setActiveStageId(a.id)}
                className={`w-full rounded-xl border p-3.5 text-left transition-colors ${
                  act
                    ? "border-navy-900 bg-navy-900 text-white dark:border-solar-amber dark:bg-solar-amber dark:text-navy-950"
                    : "border-line bg-white hover:border-solar-teal/50 dark:border-dark-border dark:bg-dark-surface"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold">Stage {a.num}: {a.title}</span>
                  <span className={`font-mono text-[11px] font-semibold ${act ? "text-solar-yellow dark:text-navy-950" : "text-solar-green"}`}>
                    {a.done}/{a.total}
                  </span>
                </div>
                <div className={`mt-2 h-1.5 overflow-hidden rounded-full ${act ? "bg-white/20" : "bg-surface-secondary dark:bg-dark-secondary"}`}>
                  <div className={`h-full ${act ? "bg-solar-amber dark:bg-navy-950" : "bg-solar-green"}`} style={{ width: `${a.pct}%` }} />
                </div>
              </button>
            );
          })}
        </div>

        <Card className="space-y-5 p-6 lg:col-span-8">
          <div className="flex flex-wrap items-start justify-between gap-3 border-b border-line pb-4 dark:border-dark-border">
            <div>
              <Badge variant="ml">Stage {activeTmpl.num} of 6</Badge>
              <h2 className="mt-2 text-lg font-bold text-ink dark:text-white">{activeTmpl.title}</h2>
              <p className="mt-1 text-xs text-ink-secondary dark:text-slate-400">{activeTmpl.summary}</p>
            </div>
            <a
              href={activeTmpl.source_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-solar-teal/35 bg-solar-teal/[0.06] px-3 py-1.5 text-xs font-semibold text-solar-teal hover:underline"
            >
              {activeTmpl.source_name} <ExternalLink className="h-3.5 w-3.5" />
            </a>
          </div>

          <div className="space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="text-xs font-semibold uppercase tracking-wider text-ink-muted">{t.navigator.checklistTitle}</div>
              <div className="flex flex-wrap gap-1.5 text-[10px]">
                <Badge variant="ml">{t.navigator.tagGuidance}</Badge>
                <Badge variant="actual">{t.navigator.tagUserRecorded}</Badge>
                <Badge variant="warning">{t.navigator.tagNoLive}</Badge>
              </div>
            </div>
            {activeTmpl.tasks.map((task: any) => {
              const checked = Boolean(activeState.tasks?.[task.id]);
              const iType = task.item_type || "user_recorded";
              return (
                <label
                  key={task.id}
                  className={`flex cursor-pointer items-start gap-3 rounded-xl border p-3 text-xs transition-colors ${
                    checked
                      ? "border-solar-green/30 bg-solar-green/[0.06] text-ink dark:text-white"
                      : "border-line bg-white hover:bg-surface-secondary/40 dark:border-dark-border dark:bg-dark-secondary/40 dark:text-slate-200"
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    disabled={isDemoView}
                    onChange={() => !isDemoView && toggleTask(activeTmpl.id, task.id)}
                    className="mt-0.5 h-4 w-4 accent-solar-green"
                  />
                  <span className={`flex-1 ${checked ? "font-medium line-through decoration-solar-green/60" : ""}`}>{task.label}</span>
                  <span className="shrink-0">
                    <Badge variant={iType === "guidance" ? "ml" : iType === "official_status_unavailable" ? "warning" : "neutral"}>
                      {iType === "guidance" ? t.navigator.tagGuidance : iType === "official_status_unavailable" ? t.navigator.tagNoLive : t.navigator.tagUserRecorded}
                    </Badge>
                  </span>
                  {checked && <CheckCircle2 className="h-4 w-4 shrink-0 text-solar-green" />}
                </label>
              );
            })}
          </div>

          <div className="rounded-xl border border-line bg-surface-secondary/40 p-4 dark:border-dark-border dark:bg-dark-secondary/40">
            <div className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-ink-muted">{t.navigator.docsTitle}</div>
            <ul className="list-disc space-y-1 pl-4 text-xs text-ink-secondary dark:text-slate-300">
              {activeTmpl.documents.map((d: string) => <li key={d}>{d}</li>)}
            </ul>
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-ink dark:text-slate-200">{t.navigator.notesLabel}</label>
            <textarea
              rows={3}
              value={activeState.notes || ""}
              disabled={isDemoView}
              onChange={(e) => !isDemoView && updateNote(activeTmpl.id, e.target.value)}
              placeholder={t.navigator.notesPlaceholder}
              className="w-full rounded-xl border border-line bg-white p-3 text-xs text-ink focus:border-solar-teal focus:outline-none disabled:opacity-65 dark:border-dark-border dark:bg-dark-secondary dark:text-white"
            />
          </div>

          <div className="flex flex-wrap justify-between gap-2 border-t border-line pt-4 dark:border-dark-border">
            <Button variant="secondary" size="sm" onClick={() => onNavigate("knowledge")}>
              {t.navigator.knowledgeBtn}
            </Button>
            <Button size="sm" loading={saving} disabled={isDemoView} onClick={() => persist(journey.stages)}>
              <Save className="h-3.5 w-3.5" /> {t.navigator.saveStageBtn}
            </Button>
          </div>
        </Card>
      </div>
    </div>
  );
}
