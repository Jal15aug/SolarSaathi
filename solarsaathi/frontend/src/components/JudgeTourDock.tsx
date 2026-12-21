import React, { useEffect, useRef } from "react";
import { ArrowLeft, ArrowRight, Presentation, Sparkles, X } from "lucide-react";
import type { MlTab } from "../App";
import { useDemo } from "../context/DemoContext";
import type { PageId } from "../lib/i18n";
import type { AdvisorResult } from "../lib/types";

interface TourStepDef {
  title: string;
  page: PageId;
  mlTab?: MlTab;
  timeHint: string;
  point: string;
  loadDemoAdvisor?: boolean;
}

const TOUR_STEPS: TourStepDef[] = [
  {
    title: "1. Problem & Measured Baseline",
    page: "command",
    timeHint: "0:00–0:25",
    point:
      "Flat 100 kWh/kWp calculators fail (79.81% Val WAPE post-meter; 210.58% raw). Across 11,869 Odisha bills (1,100 consumers), our v3 ensemble cuts error to 16.91% Val / 11.62% CV WAPE.",
  },
  {
    title: "2. Household Assessment",
    page: "advisor",
    timeHint: "0:25–0:50",
    point:
      "5-step guided wizard with bill/kWh toggle, optional sanctioned load (MMFC ₹20/kW/mo), roof shading, and active OERC FY 2026–27 Policy Registry rules.",
  },
  {
    title: "3. Solar Recommendation",
    page: "advisor",
    timeHint: "0:50–1:15",
    loadDemoAdvisor: true,
    point:
      "Sample 3 kW assessment (SYNTHETIC DEMO): transparent Energy-Charge Estimate (₹1,420 → ₹0), separated MMFC fixed charge (₹60/mo), duty/rebates excluded, and PM Surya Ghar CFA cap (₹78,000).",
  },
  {
    title: "4. AI Explanation",
    page: "copilot",
    timeHint: "1:15–1:40",
    point:
      "Rule-based TF-IDF RAG + 11 deterministic backend tools (not autonomous). Cites active FY 2026–27 policies, runs offline with zero API keys, and honestly refuses unsupported questions.",
  },
  {
    title: "5. Adoption Navigator",
    page: "navigator",
    timeHint: "1:40–2:00",
    point:
      "6-stage checklist turning recommendations into action. Every task clearly badges Guidance, User-Recorded, or No Live Tracking — zero fake government portal automation.",
  },
  {
    title: "6. ML Intelligence",
    page: "ml",
    mlTab: "performance",
    timeHint: "2:00–2:25",
    point:
      "Strict 5-fold GroupKFold CV (no consumer overlap), Bagged 2S-Res HGB (16.62% Val), Sep '26 time holdout (23.67%), split-conformal P10–P90 (80.3% active coverage), and non-causal disclosure in Explainable ML.",
  },
  {
    title: "7. DISCOM Analytics",
    page: "discom",
    timeHint: "2:25–2:45",
    point:
      "Anonymised across 5 Odisha circles (Consumer-XXXX). Active solar bills jumped from 3 (May '26) to 750 (Jun '26). Schematic circle explorer avoids inventing district GIS polygons.",
  },
  {
    title: "8. Governance & Impact",
    page: "admin",
    timeHint: "2:45–3:00",
    point:
      "Direct official-source Policy Registry (generic homepages never labelled directly verified), Firebase JWT + RBAC fail-closed (401/403), streaming CSV limits, EN/HI/OR i18n & NDA-safe staging.",
  },
];

export default function JudgeTourDock({
  onNavigate,
  onLoadAdvisorResult,
}: {
  onNavigate: (id: PageId, mlTab?: MlTab) => void;
  onLoadAdvisorResult: (r: AdvisorResult) => void;
}) {
  const { tourOpen, tourStep, setTourStep, closeTour, enableDemoMode } = useDemo();
  const wasOpenRef = useRef(false);

  const goStep = async (nextIdx: number) => {
    const clamped = Math.max(0, Math.min(TOUR_STEPS.length - 1, nextIdx));
    const def = TOUR_STEPS[clamped];
    setTourStep(clamped);
    if (def.loadDemoAdvisor) {
      const bundle = await enableDemoMode();
      const first = bundle?.sample_households?.[0]?.result;
      if (first) onLoadAdvisorResult(first);
    }
    onNavigate(def.page, def.mlTab);
  };

  useEffect(() => {
    if (tourOpen && !wasOpenRef.current) {
      const initial = TOUR_STEPS[tourStep] ?? TOUR_STEPS[0];
      onNavigate(initial.page, initial.mlTab);
    }
    wasOpenRef.current = tourOpen;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tourOpen]);

  useEffect(() => {
    if (!tourOpen) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") closeTour();
      if (e.key === "ArrowRight") goStep(tourStep + 1);
      if (e.key === "ArrowLeft") goStep(tourStep - 1);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tourOpen, tourStep]);

  if (!tourOpen) return null;
  const cur = TOUR_STEPS[tourStep] ?? TOUR_STEPS[0];

  return (
    <div
      role="region"
      aria-label="Guided Judge Demonstration"
      className="fixed bottom-4 left-1/2 z-50 w-[min(94vw,860px)] -translate-x-1/2 rounded-2xl border border-solar-amber/50 bg-navy-950/95 px-5 py-3.5 text-white shadow-2xl backdrop-blur-sm no-print"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2 text-[10.5px] font-semibold uppercase tracking-wider text-solar-yellow">
            <Presentation className="h-3.5 w-3.5" />
            <span>Judge Tour · Step {tourStep + 1} / {TOUR_STEPS.length}</span>
            <span className="rounded bg-white/10 px-1.5 py-0.5 font-mono text-slate-200">{cur.timeHint}</span>
            {cur.loadDemoAdvisor && (
              <span className="inline-flex items-center gap-1 rounded bg-solar-amber/20 px-1.5 py-0.5 text-solar-yellow">
                <Sparkles className="h-2.5 w-2.5" /> Uses Synthetic Demo Sample
              </span>
            )}
          </div>
          <div className="mt-1 text-sm font-bold text-white">{cur.title}</div>
          <p className="mt-0.5 text-xs leading-snug text-slate-300">{cur.point}</p>
        </div>

        <div className="flex shrink-0 items-center gap-1.5">
          <button
            disabled={tourStep === 0}
            onClick={() => goStep(tourStep - 1)}
            className="inline-flex h-8 items-center gap-1 rounded-lg border border-white/20 px-2.5 text-xs font-semibold text-white hover:bg-white/10 disabled:opacity-40"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Prev
          </button>
          <button
            onClick={() => (tourStep === TOUR_STEPS.length - 1 ? closeTour() : goStep(tourStep + 1))}
            className="inline-flex h-8 items-center gap-1 rounded-lg bg-solar-amber px-3 text-xs font-bold text-navy-950 hover:bg-solar-yellow"
          >
            {tourStep === TOUR_STEPS.length - 1 ? "Finish" : "Next"} <ArrowRight className="h-3.5 w-3.5" />
          </button>
          <button
            aria-label="Close Judge Tour"
            onClick={closeTour}
            className="ml-1 rounded-lg p-1.5 text-slate-300 hover:bg-white/10 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      </div>
      <div className="mt-2.5 flex gap-1">
        {TOUR_STEPS.map((s, i) => (
          <button
            key={s.title}
            title={s.title}
            onClick={() => goStep(i)}
            className={`h-1.5 flex-1 rounded-full transition-colors ${
              i === tourStep ? "bg-solar-amber" : i < tourStep ? "bg-solar-teal" : "bg-white/15 hover:bg-white/30"
            }`}
          />
        ))}
      </div>
    </div>
  );
}
