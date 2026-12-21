import React, { useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  BookOpen,
  Bot,
  ChevronLeft,
  ChevronRight,
  ClipboardCheck,
  FileText,
  FlaskConical,
  Home,
  LayoutDashboard,
  LogIn,
  LogOut,
  Menu,
  Moon,
  Presentation,
  Search,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
  Sun,
  User as UserIcon,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useDemo } from "../context/DemoContext";
import { I18N, type Lang, type PageId } from "../lib/i18n";
import type { ReadinessResponse } from "../lib/types";
import { AuthModal } from "./AuthModal";
import { CommandPalette } from "./CommandPalette";

export type { PageId };

interface NavItem {
  id: PageId;
  group: "Workspace" | "Intelligence" | "Resources" | "Administration";
  icon: React.ComponentType<{ className?: string }>;
}

export const NAV_ITEMS: NavItem[] = [
  { id: "command", group: "Workspace", icon: LayoutDashboard },
  { id: "advisor", group: "Workspace", icon: Home },
  { id: "copilot", group: "Workspace", icon: Bot },
  { id: "navigator", group: "Workspace", icon: ClipboardCheck },
  { id: "ml", group: "Intelligence", icon: FlaskConical },
  { id: "discom", group: "Intelligence", icon: BarChart3 },
  { id: "simulator", group: "Intelligence", icon: SlidersHorizontal },
  { id: "explainable", group: "Intelligence", icon: Sparkles },
  { id: "knowledge", group: "Resources", icon: BookOpen },
  { id: "reports", group: "Resources", icon: FileText },
  { id: "admin", group: "Administration", icon: Activity },
];

export function AppShell({
  active,
  onNavigate,
  readiness,
  lang,
  onLangChange,
  dark,
  onToggleDark,
  children,
}: {
  active: PageId;
  onNavigate: (id: PageId) => void;
  readiness: ReadinessResponse | null;
  lang: Lang;
  onLangChange: (l: Lang) => void;
  dark: boolean;
  onToggleDark: () => void;
  children: React.ReactNode;
}) {
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const { user, serverClaims, openAuthModal, logout, configured: authConfigured } = useAuth();
  const { demoMode, demoLoading, toggleDemoMode, openTour, demoBundle } = useDemo();
  const [collapsed, setCollapsed] = useState<boolean>(() => {
    try {
      return localStorage.getItem("solarsaathi-sidebar-collapsed") === "1";
    } catch {
      return false;
    }
  });
  const t = I18N[lang];

  const toggleCollapse = () => {
    setCollapsed((prev) => {
      const next = !prev;
      try {
        localStorage.setItem("solarsaathi-sidebar-collapsed", next ? "1" : "0");
      } catch {
        /* ignore */
      }
      return next;
    });
  };

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPaletteOpen((v) => !v);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const currentNav = NAV_ITEMS.find((n) => n.id === active) ?? NAV_ITEMS[0];

  const statusMeta = !readiness
    ? { label: t.statusChecking, cls: "border-line bg-surface-secondary text-ink-secondary dark:border-dark-border dark:bg-dark-secondary dark:text-slate-300", dot: "bg-slate-400" }
    : !readiness.ready
    ? { label: t.statusDegraded, cls: "border-status-error/30 bg-status-error/10 text-status-error dark:text-red-300", dot: "bg-status-error" }
    : readiness.llm_provider === "cloud_llm"
    ? { label: t.statusReady, cls: "border-solar-green/30 bg-solar-green/10 text-solar-green dark:text-emerald-300", dot: "bg-solar-green" }
    : { label: t.statusOfflineAi, cls: "border-solar-teal/30 bg-solar-teal/10 text-solar-teal dark:text-teal-300", dot: "bg-solar-teal" };

  const renderNav = (isMobile = false) => {
    const mini = !isMobile && collapsed;
    return (
      <div className="flex h-full flex-col bg-navy-900 text-slate-300">
        {/* Brand */}
        <div className={`flex h-16 items-center border-b border-white/[0.08] ${mini ? "justify-center px-2" : "justify-between px-4"}`}>
          <button
            onClick={() => {
              onNavigate("command");
              setDrawerOpen(false);
            }}
            className="flex min-w-0 items-center gap-2.5 text-left"
            title={t.appName}
          >
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-[10px] bg-navy-950 text-solar-amber ring-1 ring-solar-amber/40">
              <Sun className="h-5 w-5" />
            </div>
            {!mini && (
              <div className="min-w-0">
                <div className="truncate text-[15px] font-bold tracking-tight text-white">{t.appName}</div>
                <div className="truncate text-[11px] font-medium text-slate-400">{t.appSubtitle}</div>
              </div>
            )}
          </button>
          {isMobile && (
            <button
              className="rounded-lg p-1.5 text-slate-400 hover:text-white"
              onClick={() => setDrawerOpen(false)}
              aria-label="Close navigation"
            >
              <X className="h-5 w-5" />
            </button>
          )}
        </div>

        {/* Navigation Groups */}
        <nav className="flex-1 space-y-5 overflow-y-auto px-2.5 py-4">
          {(["Workspace", "Intelligence", "Resources", "Administration"] as const).map((group) => (
            <div key={group}>
              {!mini && (
                <div className="mb-1.5 px-2.5 text-[10px] font-semibold uppercase tracking-[0.1em] text-slate-400/80">
                  {t.groups[group]}
                </div>
              )}
              <div className="space-y-0.5">
                {NAV_ITEMS.filter((n) => n.group === group).map((item) => {
                  const Icon = item.icon;
                  const isActive = active === item.id;
                  return (
                    <button
                      key={item.id}
                      title={mini ? t.nav[item.id] : undefined}
                      onClick={() => {
                        onNavigate(item.id);
                        setDrawerOpen(false);
                      }}
                      className={`group relative flex w-full items-center rounded-lg text-[13.5px] font-medium transition-colors ${
                        mini ? "justify-center px-2 py-2.5" : "gap-2.5 px-2.5 py-2"
                      } ${
                        isActive
                          ? "bg-white/[0.1] text-white"
                          : "text-slate-300/85 hover:bg-white/[0.05] hover:text-white"
                      }`}
                    >
                      {isActive && (
                        <span className="absolute left-0 top-1.5 bottom-1.5 w-[3px] rounded-r bg-solar-amber" />
                      )}
                      <Icon className={`h-[18px] w-[18px] shrink-0 ${isActive ? "text-solar-amber" : "text-slate-400 group-hover:text-slate-200"}`} />
                      {!mini && <span className="truncate">{t.nav[item.id]}</span>}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        {/* Bottom Privacy & Collapse */}
        <div className="border-t border-white/[0.08] p-3">
          {!mini && (
            <div className="mb-2.5 rounded-xl border border-white/[0.08] bg-navy-950/60 p-3 text-[11px] leading-relaxed text-slate-400">
              <div className="mb-1 flex items-center gap-1.5 font-semibold text-slate-200">
                <ShieldCheck className="h-3.5 w-3.5 shrink-0 text-solar-green" />
                {t.privacyTitle}
              </div>
              {t.privacyBody}
            </div>
          )}
          {!isMobile && (
            <button
              onClick={toggleCollapse}
              title={mini ? "Expand sidebar" : "Collapse sidebar"}
              className="flex w-full items-center justify-center gap-2 rounded-lg border border-white/[0.08] bg-white/[0.03] px-2 py-2 text-xs font-medium text-slate-300 hover:bg-white/[0.08] hover:text-white"
            >
              {mini ? <ChevronRight className="h-4 w-4" /> : <><ChevronLeft className="h-4 w-4" /><span>Collapse</span></>}
            </button>
          )}
        </div>
      </div>
    );
  };

  return (
    <div className="flex min-h-screen bg-canvas dark:bg-dark-bg">
      {/* Desktop Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-30 hidden border-r border-navy-950/30 transition-[width] duration-200 lg:block ${
          collapsed ? "w-[76px]" : "w-[248px]"
        }`}
      >
        {renderNav(false)}
      </aside>

      {/* Mobile Drawer */}
      {drawerOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="w-[248px] shadow-2xl">{renderNav(true)}</div>
          <div className="flex-1 bg-navy-950/60 backdrop-blur-[2px]" onClick={() => setDrawerOpen(false)} />
        </div>
      )}

      {/* Main Column */}
      <div className={`flex min-w-0 flex-1 flex-col transition-[padding] duration-200 ${collapsed ? "lg:pl-[76px]" : "lg:pl-[248px]"}`}>
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-3 border-b border-line bg-white/95 px-4 backdrop-blur-md dark:border-dark-border dark:bg-dark-surface/95 sm:px-6 lg:px-8">
          <div className="flex min-w-0 items-center gap-3">
            <button
              className="rounded-lg border border-line p-2 text-ink-secondary hover:bg-surface-secondary dark:border-dark-border dark:text-slate-300 dark:hover:bg-dark-secondary lg:hidden"
              onClick={() => setDrawerOpen(true)}
              aria-label="Open navigation"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div className="flex min-w-0 items-center gap-2 text-xs">
              <span className="hidden text-ink-muted sm:inline">{t.groups[currentNav.group]}</span>
              <span className="hidden text-ink-muted sm:inline">/</span>
              <span className="truncate font-semibold text-ink dark:text-white">{t.nav[active]}</span>
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-2">
            {/* Global Search / Command Palette */}
            <button
              onClick={() => setPaletteOpen(true)}
              className="inline-flex h-9 items-center gap-2 rounded-lg border border-line bg-surface-secondary/70 px-3 text-xs text-ink-secondary transition-colors hover:border-solar-teal/50 hover:text-ink dark:border-dark-border dark:bg-dark-secondary dark:text-slate-300"
              aria-label="Open global search"
            >
              <Search className="h-3.5 w-3.5" />
              <span className="hidden md:inline">{t.common.search}</span>
              <kbd className="hidden rounded border border-line bg-white px-1.5 py-0.5 font-mono text-[10px] text-ink-muted dark:border-dark-border dark:bg-dark-surface md:inline">
                Ctrl K
              </kbd>
            </button>

            {/* System Readiness Indicator */}
            <button
              onClick={() => onNavigate("admin")}
              title="Open System Readiness & Health"
              className={`hidden h-9 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full border px-3 text-[11px] font-semibold sm:inline-flex ${statusMeta.cls}`}
            >
              <span className={`h-1.5 w-1.5 rounded-full ${statusMeta.dot}`} />
              {statusMeta.label}
            </button>

            {/* Hackathon Demo Mode & Guided Judge Tour */}
            <button
              onClick={toggleDemoMode}
              disabled={demoLoading}
              title="Toggle isolated synthetic Demo Mode"
              className={`inline-flex h-9 shrink-0 items-center gap-1 whitespace-nowrap rounded-lg border px-2.5 text-xs font-semibold transition-colors ${
                demoMode
                  ? "border-solar-amber bg-solar-amber text-navy-950"
                  : "border-line bg-white text-ink-secondary hover:bg-surface-secondary hover:text-ink dark:border-dark-border dark:bg-dark-secondary dark:text-slate-200"
              }`}
            >
              <Sparkles className="h-3.5 w-3.5" />
              <span className="hidden xl:inline">{demoMode ? "Demo ON" : "Demo"}</span>
            </button>
            <button
              onClick={openTour}
              title="Start 8-step Guided Judge Demonstration"
              className="hidden h-9 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-lg border border-solar-teal/40 bg-solar-teal/10 px-2.5 text-xs font-semibold text-solar-teal transition-colors hover:bg-solar-teal/20 sm:inline-flex dark:text-teal-300"
            >
              <Presentation className="h-3.5 w-3.5" />
              <span className="hidden lg:inline">Judge Tour</span>
            </button>

            {/* Language Selector */}
            <select
              value={lang}
              onChange={(e) => onLangChange(e.target.value as Lang)}
              aria-label="Language"
              className="h-9 rounded-lg border border-line bg-white px-2 text-xs font-semibold text-ink dark:border-dark-border dark:bg-dark-secondary dark:text-slate-200"
            >
              <option value="en">EN</option>
              <option value="hi">हिन्दी</option>
              <option value="or">ଓଡ଼ିଆ</option>
            </select>

            {/* Theme Toggle */}
            <button
              onClick={onToggleDark}
              aria-label={dark ? "Switch to light theme" : "Switch to dark theme"}
              title={dark ? "Light theme" : "Dark theme"}
              className="flex h-9 w-9 items-center justify-center rounded-lg border border-line bg-white text-ink-secondary hover:bg-surface-secondary hover:text-ink dark:border-dark-border dark:bg-dark-secondary dark:text-solar-amber dark:hover:bg-dark-bg"
            >
              {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>

            {/* Firebase Auth Control */}
            {authConfigured && (
              user ? (
                <div className="relative">
                  <button
                    onClick={() => setUserMenuOpen((v) => !v)}
                    className="inline-flex h-9 items-center gap-2 rounded-lg border border-line bg-white px-2.5 text-xs font-semibold text-ink hover:bg-surface-secondary dark:border-dark-border dark:bg-dark-secondary dark:text-white"
                    aria-label="Account menu"
                  >
                    {user.photoURL ? (
                      <img src={user.photoURL} alt="" className="h-5 w-5 rounded-full object-cover" referrerPolicy="no-referrer" />
                    ) : (
                      <UserIcon className="h-4 w-4 text-solar-teal" />
                    )}
                    <span className="hidden max-w-[110px] truncate md:inline">
                      {user.displayName || user.email?.split("@")[0]}
                    </span>
                  </button>
                  {userMenuOpen && (
                    <>
                      <div className="fixed inset-0 z-30" onClick={() => setUserMenuOpen(false)} />
                      <div className="absolute right-0 z-40 mt-2 w-60 rounded-xl border border-line bg-white p-3 shadow-elevated dark:border-dark-border dark:bg-dark-surface">
                        <div className="truncate text-xs font-semibold text-ink dark:text-white">
                          {user.displayName || "Signed-in User"}
                        </div>
                        <div className="truncate text-[11px] text-ink-muted">{user.email}</div>
                        <div className="mt-2 flex flex-wrap gap-1.5 text-[10.5px]">
                          <span className={`rounded-full px-2 py-0.5 font-semibold ${serverClaims ? "bg-solar-green/10 text-solar-green" : "bg-surface-secondary text-ink-muted"}`}>
                            {serverClaims ? "Backend verified" : "Client signed in"}
                          </span>
                          {serverClaims?.is_admin && (
                            <span className="rounded-full bg-solar-amber/15 px-2 py-0.5 font-semibold text-[#9A6008] dark:text-solar-yellow">
                              Admin
                            </span>
                          )}
                        </div>
                        <button
                          onClick={async () => {
                            setUserMenuOpen(false);
                            await logout();
                          }}
                          className="mt-3 flex w-full items-center gap-2 rounded-lg border border-line px-3 py-1.5 text-xs font-semibold text-status-error hover:bg-status-error/[0.06] dark:border-dark-border"
                        >
                          <LogOut className="h-3.5 w-3.5" /> Sign Out
                        </button>
                      </div>
                    </>
                  )}
                </div>
              ) : (
                <button
                  onClick={openAuthModal}
                  className="inline-flex h-9 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-lg bg-navy-900 px-3 text-xs font-semibold text-white transition-colors hover:bg-navy-800 dark:bg-solar-amber dark:text-navy-950"
                >
                  <LogIn className="h-3.5 w-3.5" /> {t.common.signIn}
                </button>
              )
            )}
          </div>
        </header>

        {demoMode && (
          <div className="border-b border-solar-amber/40 bg-solar-amber/15 px-4 py-2 text-center text-xs font-medium text-[#6B4405] dark:bg-solar-amber/20 dark:text-amber-100">
            <strong>SYNTHETIC DEMO MODE ACTIVE:</strong>{" "}
            {demoBundle?.disclaimer ??
              "Sample assessments, Copilot threads & checklist previews are isolated from real user records. ML metrics and DISCOM analytics remain actual hackathon dataset results."}{" "}
            <button onClick={toggleDemoMode} className="ml-2 font-bold underline">
              Exit Demo
            </button>
          </div>
        )}

        <main className="mx-auto w-full max-w-[1440px] flex-1 px-4 py-6 sm:px-6 lg:px-8 fade-in">
          {children}
        </main>

        <footer className="border-t border-line bg-white px-6 py-4 text-xs text-ink-secondary dark:border-dark-border dark:bg-dark-surface dark:text-slate-400">
          <div className="mx-auto flex max-w-[1440px] flex-col justify-between gap-2 sm:flex-row">
            <span>
              <strong className="text-ink dark:text-white">SolarSaathi</strong> · {t.hackathonTag} ({t.problemTag}) · Team The Blackouts
            </span>
            <span>OERC FY 2026–27 · PM Surya Ghar CFA · CEA CO₂ v22.0</span>
          </div>
        </footer>
      </div>

      <CommandPalette open={paletteOpen} lang={lang} onClose={() => setPaletteOpen(false)} onNavigate={onNavigate} />
      <AuthModal />
    </div>
  );
}
