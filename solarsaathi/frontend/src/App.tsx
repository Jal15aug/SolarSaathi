import React, { Suspense, lazy, useEffect, useState } from "react";
import { AppShell, type PageId } from "./components/AppShell";
import JudgeTourDock from "./components/JudgeTourDock";
import { LoadingState, ToastProvider } from "./components/ui";
import { AuthProvider } from "./context/AuthContext";
import { DemoProvider } from "./context/DemoContext";
import { LangProvider } from "./context/LangContext";
import { api } from "./lib/api";
import type { Lang } from "./lib/i18n";
import type { AdvisorResult, ReadinessResponse } from "./lib/types";

const ExecutiveCommandCentre = lazy(() => import("./pages/ExecutiveCommandCentre"));
const HouseholdAdvisor = lazy(() => import("./pages/HouseholdAdvisor"));
const SolarAICopilot = lazy(() => import("./pages/SolarAICopilot"));
const SolarAdoptionNavigator = lazy(() => import("./pages/SolarAdoptionNavigator"));
const PredictionLab = lazy(() => import("./pages/PredictionLab"));
const DiscomIntelligence = lazy(() => import("./pages/DiscomIntelligence"));
const WhatIfSimulator = lazy(() => import("./pages/WhatIfSimulator"));
const ExplainableML = lazy(() => import("./pages/ExplainableML"));
const KnowledgeHub = lazy(() => import("./pages/KnowledgeHub"));
const ReportGenerator = lazy(() => import("./pages/ReportGenerator"));
const AdminMonitoring = lazy(() => import("./pages/AdminMonitoring"));

const VALID_PAGES: PageId[] = [
  "command",
  "advisor",
  "copilot",
  "navigator",
  "ml",
  "discom",
  "simulator",
  "explainable",
  "knowledge",
  "reports",
  "admin",
];

function readHashPage(): PageId {
  const raw = window.location.hash.replace(/^#\/?/, "").trim() as PageId;
  return VALID_PAGES.includes(raw) ? raw : "command";
}

export type MlTab = "dataset" | "performance" | "explorer" | "monitoring";

export default function App() {
  const [page, setPage] = useState<PageId>(readHashPage);
  const [mlTab, setMlTab] = useState<MlTab>("performance");
  const [lang, setLang] = useState<Lang>(() => {
    try {
      const saved = localStorage.getItem("solarsaathi-lang") as Lang;
      return saved === "hi" || saved === "or" ? saved : "en";
    } catch {
      return "en";
    }
  });
  const [dark, setDark] = useState<boolean>(() => {
    try {
      return localStorage.getItem("solarsaathi-theme") === "dark";
    } catch {
      return false;
    }
  });
  const [readiness, setReadiness] = useState<ReadinessResponse | null>(null);
  const [advisorResult, setAdvisorResult] = useState<AdvisorResult | null>(null);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    try {
      localStorage.setItem("solarsaathi-theme", dark ? "dark" : "light");
    } catch {
      /* ignore */
    }
  }, [dark]);

  useEffect(() => {
    try {
      localStorage.setItem("solarsaathi-lang", lang);
    } catch {
      /* ignore */
    }
  }, [lang]);

  useEffect(() => {
    const onHash = () => setPage(readHashPage());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  const navigate = (id: PageId, targetMlTab?: MlTab) => {
    if (id === "ml" && targetMlTab) setMlTab(targetMlTab);
    setPage(id);
    if (window.location.hash !== `#/${id}`) {
      window.location.hash = `#/${id}`;
    }
    window.scrollTo({ top: 0, behavior: "instant" as ScrollBehavior });
  };

  const refreshReadiness = () => {
    api
      .ready()
      .then((r) => setReadiness(r))
      .catch(() =>
        setReadiness({
          ready: false,
          status: "unavailable",
          llm_provider: "offline",
          admin_auth_configured: false,
          checks: [],
        })
      );
  };

  useEffect(() => {
    let active = true;
    const probe = (retryLeft: number) => {
      api
        .ready()
        .then((r) => active && setReadiness(r))
        .catch(() => {
          if (!active) return;
          if (retryLeft > 0) setTimeout(() => probe(retryLeft - 1), 1500);
          else
            setReadiness({
              ready: false,
              status: "unavailable",
              llm_provider: "offline",
              admin_auth_configured: false,
              checks: [],
            });
        });
    };
    probe(2);
    return () => {
      active = false;
    };
  }, []);

  return (
    <ToastProvider>
      <AuthProvider>
      <DemoProvider>
      <LangProvider lang={lang} setLang={setLang}>
      <AppShell
        active={page}
        onNavigate={(id) => navigate(id)}
        readiness={readiness}
        lang={lang}
        onLangChange={setLang}
        dark={dark}
        onToggleDark={() => setDark((d) => !d)}
      >
        <Suspense fallback={<LoadingState label="Loading module..." />}>
          {page === "command" && (
            <ExecutiveCommandCentre
              onNavigate={navigate}
              readiness={readiness}
              onRefreshReadiness={refreshReadiness}
              dark={dark}
              lang={lang}
            />
          )}
          {page === "advisor" && (
            <HouseholdAdvisor
              result={advisorResult}
              onResultChange={setAdvisorResult}
              onNavigate={navigate}
              dark={dark}
            />
          )}
          {page === "copilot" && (
            <SolarAICopilot advisorResult={advisorResult} onNavigate={navigate} lang={lang} />
          )}
          {page === "navigator" && (
            <SolarAdoptionNavigator advisorResult={advisorResult} onNavigate={navigate} lang={lang} />
          )}
          {page === "ml" && <PredictionLab initialTab={mlTab} dark={dark} />}
          {page === "discom" && <DiscomIntelligence dark={dark} />}
          {page === "simulator" && <WhatIfSimulator dark={dark} />}
          {page === "explainable" && <ExplainableML dark={dark} />}
          {page === "knowledge" && <KnowledgeHub />}
          {page === "reports" && <ReportGenerator advisorResult={advisorResult} />}
          {page === "admin" && <AdminMonitoring />}
        </Suspense>
      </AppShell>
      <JudgeTourDock onNavigate={navigate} onLoadAdvisorResult={setAdvisorResult} />
      </LangProvider>
      </DemoProvider>
      </AuthProvider>
    </ToastProvider>
  );
}
