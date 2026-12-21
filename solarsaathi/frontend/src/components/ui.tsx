import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, Info, Loader2, Sparkles, X } from "lucide-react";
import type { ExplanationLayer } from "../lib/types";

export type BadgeVariant = "actual" | "ml" | "estimate" | "ai" | "warning" | "error" | "neutral";

const BADGE_STYLES: Record<BadgeVariant, string> = {
  actual: "bg-navy-900/[0.06] text-navy-900 border-navy-900/15 dark:bg-white/10 dark:text-slate-100 dark:border-white/15",
  ml: "bg-solar-green/10 text-solar-green border-solar-green/25 dark:bg-solar-green/20 dark:text-emerald-300 dark:border-solar-green/35",
  estimate: "bg-solar-amber/15 text-[#9A6008] border-solar-amber/35 dark:bg-solar-amber/15 dark:text-solar-yellow dark:border-solar-amber/30",
  ai: "bg-solar-teal/10 text-solar-teal border-solar-teal/25 dark:bg-solar-teal/20 dark:text-teal-300 dark:border-solar-teal/35",
  warning: "bg-[#C27B13]/10 text-[#9A6008] border-[#C27B13]/30 dark:text-amber-300",
  error: "bg-status-error/10 text-status-error border-status-error/25 dark:text-red-300",
  neutral: "bg-surface-secondary text-ink-secondary border-line dark:bg-dark-secondary dark:text-slate-300 dark:border-dark-border",
};

export function Badge({
  children,
  variant = "neutral",
  className = "",
}: {
  children: React.ReactNode;
  variant?: BadgeVariant;
  className?: string;
}) {
  return (
    <span
      className={`inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-[0.01em] ${BADGE_STYLES[variant]} ${className}`}
    >
      {children}
    </span>
  );
}

export type ButtonVariant = "primary" | "secondary" | "tertiary" | "destructive";

const BUTTON_STYLES: Record<ButtonVariant, string> = {
  primary:
    "bg-navy-900 text-white hover:bg-navy-800 active:bg-navy-950 dark:bg-solar-amber dark:text-navy-950 dark:hover:bg-solar-yellow shadow-sm",
  secondary:
    "bg-white text-navy-900 border border-line hover:bg-surface-secondary dark:bg-dark-surface dark:text-slate-100 dark:border-dark-border dark:hover:bg-dark-secondary",
  tertiary:
    "bg-transparent text-solar-teal hover:bg-solar-teal/10 dark:text-teal-300 dark:hover:bg-teal-900/30",
  destructive:
    "bg-status-error text-white hover:bg-red-700 active:bg-red-800 shadow-sm",
};

export function Button({
  variant = "primary",
  size = "md",
  loading = false,
  disabled,
  className = "",
  children,
  ...rest
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ButtonVariant;
  size?: "sm" | "md";
  loading?: boolean;
}) {
  const sizes = size === "sm" ? "h-8 px-3 text-xs gap-1.5 rounded-lg" : "h-10 px-4 text-[13px] gap-2 rounded-[10px]";
  return (
    <button
      disabled={disabled || loading}
      className={`inline-flex shrink-0 items-center justify-center font-semibold transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${sizes} ${BUTTON_STYLES[variant]} ${className}`}
      {...rest}
    >
      {loading && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
      {children}
    </button>
  );
}

export function Card({
  children,
  className = "",
  interactive = false,
  onClick,
}: {
  children: React.ReactNode;
  className?: string;
  interactive?: boolean;
  onClick?: () => void;
}) {
  const interactiveCls = interactive
    ? "cursor-pointer hover:border-solar-teal/50 hover:shadow-elevated transition-all"
    : "";
  const hasCustomBg = /\bbg-/.test(className);
  const bgCls = hasCustomBg ? "" : "bg-white dark:bg-dark-surface";
  return (
    <div
      onClick={onClick}
      className={`rounded-2xl border border-line shadow-card dark:border-dark-border ${bgCls} ${interactiveCls} ${className}`}
    >
      {children}
    </div>
  );
}

export function PageHeader({
  title,
  subtitle,
  badge,
  badgeVariant = "neutral",
  actions,
}: {
  title: string;
  subtitle: string;
  badge?: string;
  badgeVariant?: BadgeVariant;
  actions?: React.ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-col gap-3 border-b border-line pb-5 dark:border-dark-border sm:flex-row sm:items-end sm:justify-between">
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-2.5">
          <h1 className="text-[26px] font-bold leading-tight tracking-tight text-ink dark:text-white sm:text-[30px]">
            {title}
          </h1>
          {badge && <Badge variant={badgeVariant}>{badge}</Badge>}
        </div>
        <p className="mt-1 text-sm text-ink-secondary dark:text-slate-400">{subtitle}</p>
      </div>
      {actions && <div className="flex shrink-0 flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

export function StatCard({
  label,
  value,
  sub,
  icon,
  accent = "navy",
  badge,
}: {
  label: string;
  value: string;
  sub?: string;
  icon?: React.ReactNode;
  accent?: "navy" | "green" | "teal" | "amber" | "error";
  badge?: React.ReactNode;
}) {
  const iconCls =
    accent === "green"
      ? "bg-solar-green/10 text-solar-green dark:bg-solar-green/20 dark:text-emerald-300"
      : accent === "teal"
      ? "bg-solar-teal/10 text-solar-teal dark:bg-solar-teal/20 dark:text-teal-300"
      : accent === "amber"
      ? "bg-solar-amber/15 text-[#B4700C] dark:bg-solar-amber/20 dark:text-solar-yellow"
      : accent === "error"
      ? "bg-status-error/10 text-status-error dark:bg-status-error/20 dark:text-red-300"
      : "bg-surface-secondary text-navy-900 dark:bg-dark-secondary dark:text-slate-200";

  return (
    <Card className="p-5">
      <div className="flex items-start justify-between gap-2">
        <span className="text-[11px] font-semibold uppercase tracking-[0.06em] text-ink-secondary dark:text-slate-400">
          {label}
        </span>
        {icon && <div className={`shrink-0 rounded-lg p-2 ${iconCls}`}>{icon}</div>}
      </div>
      <div className="mt-2.5 flex items-baseline gap-2">
        <span className="text-[28px] font-bold leading-none tracking-tight text-ink tabular-nums dark:text-white">
          {value}
        </span>
        {badge}
      </div>
      {sub && <div className="mt-2 text-xs text-ink-secondary dark:text-slate-400">{sub}</div>}
    </Card>
  );
}

export function ChartCard({
  title,
  subtitle,
  badge,
  badgeVariant,
  actions,
  children,
  className = "",
}: {
  title: string;
  subtitle?: string;
  badge?: string;
  badgeVariant?: BadgeVariant;
  actions?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <Card className={`p-5 ${className}`}>
      <div className="mb-4 flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <h3 className="text-[15px] font-semibold text-ink dark:text-white">{title}</h3>
          {subtitle && <p className="mt-0.5 text-xs text-ink-secondary dark:text-slate-400">{subtitle}</p>}
        </div>
        <div className="flex shrink-0 items-center gap-2">
          {actions}
          {badge && <Badge variant={badgeVariant}>{badge}</Badge>}
        </div>
      </div>
      {children}
    </Card>
  );
}

export function Tabs<T extends string>({
  items,
  active,
  onChange,
}: {
  items: ReadonlyArray<{ id: T; label: string; icon?: React.ReactNode }>;
  active: T;
  onChange: (id: T) => void;
}) {
  return (
    <div className="flex flex-wrap gap-1 rounded-xl border border-line bg-surface-secondary/70 p-1 dark:border-dark-border dark:bg-dark-secondary">
      {items.map((item) => {
        const isAct = active === item.id;
        return (
          <button
            key={item.id}
            onClick={() => onChange(item.id)}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors ${
              isAct
                ? "bg-white text-navy-900 shadow-sm dark:bg-dark-surface dark:text-white"
                : "text-ink-secondary hover:text-ink dark:text-slate-400 dark:hover:text-slate-200"
            }`}
          >
            {item.icon}
            {item.label}
          </button>
        );
      })}
    </div>
  );
}

export function Skeleton({ className = "h-4 w-full" }: { className?: string }) {
  return <div className={`animate-pulse rounded-lg bg-slate-200/80 dark:bg-slate-700/60 ${className}`} />;
}

export function LoadingState({ label = "Loading data..." }: { label?: string }) {
  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2 text-xs font-medium text-ink-secondary dark:text-slate-400">
        <Loader2 className="h-3.5 w-3.5 animate-spin text-solar-teal" />
        <span>{label}</span>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[1, 2, 3, 4].map((i) => (
          <Card key={i} className="p-5 space-y-3">
            <Skeleton className="h-3 w-24" />
            <Skeleton className="h-8 w-28" />
            <Skeleton className="h-3 w-36" />
          </Card>
        ))}
      </div>
      <Card className="p-5">
        <Skeleton className="h-5 w-48 mb-4" />
        <Skeleton className="h-60 w-full" />
      </Card>
    </div>
  );
}

export function ErrorBanner({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="flex items-start justify-between gap-3 rounded-xl border border-status-error/30 bg-status-error/[0.06] p-4 text-sm text-status-error dark:bg-status-error/15 dark:text-red-300">
      <div className="flex items-start gap-2.5">
        <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
        <span>{message}</span>
      </div>
      {onRetry && (
        <Button variant="secondary" size="sm" onClick={onRetry}>
          Retry
        </Button>
      )}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
  icon,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
  icon?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-line bg-white px-6 py-12 text-center dark:border-dark-border dark:bg-dark-surface">
      <div className="mb-3 rounded-full bg-surface-secondary p-3 text-ink-muted dark:bg-dark-secondary">
        {icon ?? <Info className="h-5 w-5" />}
      </div>
      <h3 className="text-sm font-semibold text-ink dark:text-white">{title}</h3>
      <p className="mt-1 max-w-md text-xs text-ink-secondary dark:text-slate-400">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ServiceStatusDot({ status, label }: { status: "available" | "warning" | "unavailable"; label: string }) {
  const cls =
    status === "available"
      ? "bg-solar-green text-solar-green border-solar-green/25 bg-solar-green/10"
      : status === "warning"
      ? "bg-[#C27B13] text-[#9A6008] border-[#C27B13]/30 bg-[#C27B13]/10 dark:text-amber-300"
      : "bg-status-error text-status-error border-status-error/25 bg-status-error/10 dark:text-red-300";
  const dot =
    status === "available" ? "bg-solar-green" : status === "warning" ? "bg-[#C27B13]" : "bg-status-error";
  return (
    <span className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${cls}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />
      {label}
    </span>
  );
}

export function FormField({
  label,
  hint,
  error,
  required,
  children,
}: {
  label: string;
  hint?: string;
  error?: string;
  required?: boolean;
  children: React.ReactNode;
}) {
  return (
    <label className="block space-y-1">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-semibold text-ink dark:text-slate-200">
          {label} {required && <span className="text-status-error">*</span>}
        </span>
        {hint && <span className="text-[11px] text-ink-muted dark:text-slate-400">{hint}</span>}
      </div>
      {children}
      {error && <p className="text-[11px] font-medium text-status-error">{error}</p>}
    </label>
  );
}

export function Modal({
  open,
  title,
  onClose,
  children,
  footer,
}: {
  open: boolean;
  title: string;
  onClose: () => void;
  children: React.ReactNode;
  footer?: React.ReactNode;
}) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-navy-950/60 backdrop-blur-[2px]" onClick={onClose} />
      <div
        role="dialog"
        aria-modal="true"
        className="relative z-10 w-full max-w-lg rounded-2xl border border-line bg-white shadow-elevated dark:border-dark-border dark:bg-dark-surface"
      >
        <div className="flex items-center justify-between border-b border-line px-5 py-4 dark:border-dark-border">
          <h3 className="text-base font-semibold text-ink dark:text-white">{title}</h3>
          <button
            onClick={onClose}
            aria-label="Close"
            className="rounded-lg p-1 text-ink-muted hover:bg-surface-secondary hover:text-ink dark:hover:bg-dark-secondary"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="max-h-[70vh] overflow-y-auto p-5">{children}</div>
        {footer && (
          <div className="flex justify-end gap-2 border-t border-line px-5 py-3 dark:border-dark-border">
            {footer}
          </div>
        )}
      </div>
    </div>
  );
}

export function Drawer({
  open,
  title,
  subtitle,
  onClose,
  children,
}: {
  open: boolean;
  title: string;
  subtitle?: string;
  onClose: () => void;
  children: React.ReactNode;
}) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      <div className="absolute inset-0 bg-navy-950/50 backdrop-blur-[2px]" onClick={onClose} />
      <aside className="relative z-10 flex h-full w-full max-w-xl flex-col border-l border-line bg-white shadow-elevated dark:border-dark-border dark:bg-dark-surface">
        <div className="flex items-start justify-between gap-3 border-b border-line px-6 py-4 dark:border-dark-border">
          <div>
            <h3 className="text-base font-bold text-ink dark:text-white">{title}</h3>
            {subtitle && <p className="mt-0.5 text-xs text-ink-secondary dark:text-slate-400">{subtitle}</p>}
          </div>
          <button
            onClick={onClose}
            aria-label="Close drawer"
            className="rounded-lg p-1.5 text-ink-muted hover:bg-surface-secondary hover:text-ink dark:hover:bg-dark-secondary"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="flex-1 overflow-y-auto p-6">{children}</div>
      </aside>
    </div>
  );
}

export function ExplainabilityBox({ data }: { data: ExplanationLayer }) {
  return (
    <Card className="border-solar-teal/25 bg-solar-teal/[0.03] p-5 dark:border-solar-teal/30 dark:bg-solar-teal/10">
      <div className="mb-3 flex items-center gap-2">
        <div className="rounded-lg bg-solar-teal/15 p-1.5 text-solar-teal dark:text-teal-300">
          <Sparkles className="h-4 w-4" />
        </div>
        <div>
          <h3 className="text-sm font-semibold text-ink dark:text-white">Transparency &amp; Explanation</h3>
          <p className="text-[11px] text-ink-secondary dark:text-slate-400">
            Inputs, rationale, assumptions, and documented limitations
          </p>
        </div>
      </div>
      <div className="space-y-3 text-[13px] text-ink-secondary dark:text-slate-300">
        <div>
          <span className="font-semibold text-ink dark:text-white">Result: </span>
          {data.what_recommended}
        </div>
        <div>
          <span className="font-semibold text-ink dark:text-white">Rationale: </span>
          {data.why_recommended}
        </div>
        <div className="grid gap-3 pt-1 md:grid-cols-2">
          <div className="rounded-xl border border-line bg-white p-3.5 dark:border-dark-border dark:bg-dark-surface">
            <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-ink-muted">Assumptions</div>
            <ul className="list-disc space-y-1 pl-4 text-xs text-ink-secondary dark:text-slate-300">
              {data.assumptions.map((a, i) => (
                <li key={i}>{a}</li>
              ))}
            </ul>
          </div>
          <div className="rounded-xl border border-solar-amber/35 bg-solar-amber/[0.08] p-3.5 dark:border-solar-amber/30 dark:bg-solar-amber/10">
            <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#9A6008] dark:text-solar-yellow">
              Limitations
            </div>
            <ul className="list-disc space-y-1 pl-4 text-xs text-[#7A4B05] dark:text-amber-100">
              {data.limitations.map((l, i) => (
                <li key={i}>{l}</li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </Card>
  );
}

/* Lightweight Toast notifications */
interface ToastItem {
  id: number;
  message: string;
  kind: "success" | "error" | "info";
}

const ToastCtx = createContext<{ push: (msg: string, kind?: ToastItem["kind"]) => void }>({ push: () => {} });

export function useToast() {
  return useContext(ToastCtx);
}

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [items, setItems] = useState<ToastItem[]>([]);
  const push = useCallback((message: string, kind: ToastItem["kind"] = "success") => {
    const id = Date.now() + Math.floor(Math.random() * 1000);
    setItems((prev) => [...prev, { id, message, kind }]);
    setTimeout(() => setItems((prev) => prev.filter((x) => x.id !== id)), 3600);
  }, []);

  return (
    <ToastCtx.Provider value={{ push }}>
      {children}
      <div className="fixed bottom-4 right-4 z-[60] flex max-w-sm flex-col gap-2">
        {items.map((t) => (
          <div
            key={t.id}
            className={`flex items-center gap-2 rounded-xl border px-4 py-2.5 text-xs font-medium shadow-elevated ${
              t.kind === "success"
                ? "border-solar-green/30 bg-white text-solar-green dark:bg-dark-surface dark:text-emerald-300"
                : t.kind === "error"
                ? "border-status-error/30 bg-white text-status-error dark:bg-dark-surface dark:text-red-300"
                : "border-status-info/30 bg-white text-status-info dark:bg-dark-surface dark:text-blue-300"
            }`}
          >
            {t.kind === "success" ? (
              <CheckCircle2 className="h-4 w-4 shrink-0" />
            ) : t.kind === "error" ? (
              <AlertCircle className="h-4 w-4 shrink-0" />
            ) : (
              <Info className="h-4 w-4 shrink-0" />
            )}
            <span className="flex-1">{t.message}</span>
            <button onClick={() => setItems((p) => p.filter((x) => x.id !== t.id))} aria-label="Dismiss">
              <X className="h-3.5 w-3.5 opacity-60 hover:opacity-100" />
            </button>
          </div>
        ))}
      </div>
    </ToastCtx.Provider>
  );
}
