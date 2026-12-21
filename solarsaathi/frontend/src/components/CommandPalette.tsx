import React, { useEffect, useState } from "react";
import { ArrowRight, BookOpen, CornerDownLeft, Search, X } from "lucide-react";
import { api } from "../lib/api";
import { I18N, type Lang, type PageId } from "../lib/i18n";
import type { KnowledgeItem } from "../lib/types";

const ALL_PAGES: Array<{ id: PageId; desc: string; group: string }> = [
  { id: "command", desc: "Executive overview, trends & readiness", group: "Workspace" },
  { id: "advisor", desc: "5-step rooftop solar sizing & savings wizard", group: "Workspace" },
  { id: "copilot", desc: "Tool-enabled AI assistant & chat history", group: "Workspace" },
  { id: "navigator", desc: "6-stage solar adoption checklist & readiness score", group: "Workspace" },
  { id: "ml", desc: "Dataset schema, metrics, prediction & monitoring", group: "Intelligence" },
  { id: "discom", desc: "Circle analytics, heatmap & anomaly queue", group: "Intelligence" },
  { id: "simulator", desc: "Interactive sliders & saved scenario comparison", group: "Intelligence" },
  { id: "explainable", desc: "Global importance, regime errors & limitations", group: "Intelligence" },
  { id: "knowledge", desc: "Verified policies, tariffs & O&M library", group: "Resources" },
  { id: "reports", desc: "Generate print-PDF, HTML & CSV reports", group: "Resources" },
  { id: "admin", desc: "System readiness, logs & protected ops", group: "Administration" },
];

export function CommandPalette({
  open,
  lang,
  onClose,
  onNavigate,
}: {
  open: boolean;
  lang: Lang;
  onClose: () => void;
  onNavigate: (id: PageId) => void;
}) {
  const [query, setQuery] = useState("");
  const [kbItems, setKbItems] = useState<KnowledgeItem[]>([]);
  const t = I18N[lang];

  useEffect(() => {
    if (!open) {
      setQuery("");
      setKbItems([]);
      return;
    }
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  useEffect(() => {
    if (!open) return;
    const trimmed = query.trim();
    if (trimmed.length < 2) {
      setKbItems([]);
      return;
    }
    const timer = setTimeout(() => {
      api.knowledge(trimmed).then((r) => setKbItems(r.items.slice(0, 4))).catch(() => setKbItems([]));
    }, 150);
    return () => clearTimeout(timer);
  }, [query, open]);

  if (!open) return null;

  const q = query.trim().toLowerCase();
  const matchedPages = ALL_PAGES.filter((p) => {
    if (!q) return true;
    return t.nav[p.id].toLowerCase().includes(q) || p.desc.toLowerCase().includes(q) || p.group.toLowerCase().includes(q);
  });

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center px-4 pt-[12vh]">
      <div className="absolute inset-0 bg-navy-950/60 backdrop-blur-[2px]" onClick={onClose} />
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Global search and command palette"
        className="relative z-10 w-full max-w-xl overflow-hidden rounded-2xl border border-line bg-white shadow-elevated dark:border-dark-border dark:bg-dark-surface"
      >
        <div className="flex items-center gap-3 border-b border-line px-4 py-3.5 dark:border-dark-border">
          <Search className="h-4 w-4 shrink-0 text-ink-muted" />
          <input
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t.searchPlaceholder}
            className="flex-1 bg-transparent text-sm text-ink placeholder:text-ink-muted focus:outline-none dark:text-white"
            onKeyDown={(e) => {
              if (e.key === "Enter" && matchedPages.length > 0) {
                onNavigate(matchedPages[0].id);
                onClose();
              }
            }}
          />
          <button
            onClick={onClose}
            aria-label="Close search"
            className="rounded-md p-1 text-ink-muted hover:bg-surface-secondary dark:hover:bg-dark-secondary"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="max-h-[60vh] overflow-y-auto p-2">
          <div className="px-2.5 py-1.5 text-[10px] font-semibold uppercase tracking-wider text-ink-muted">
            Navigation
          </div>
          {matchedPages.length === 0 ? (
            <div className="px-3 py-4 text-xs text-ink-muted">No matching pages for “{query}”.</div>
          ) : (
            matchedPages.map((p) => (
              <button
                key={p.id}
                onClick={() => {
                  onNavigate(p.id);
                  onClose();
                }}
                className="flex w-full items-center justify-between gap-3 rounded-lg px-3 py-2.5 text-left transition-colors hover:bg-surface-secondary dark:hover:bg-dark-secondary"
              >
                <div className="min-w-0">
                  <div className="text-[13px] font-semibold text-ink dark:text-white">{t.nav[p.id]}</div>
                  <div className="truncate text-[11.5px] text-ink-secondary dark:text-slate-400">{p.desc}</div>
                </div>
                <ArrowRight className="h-3.5 w-3.5 shrink-0 text-ink-muted" />
              </button>
            ))
          )}

          {kbItems.length > 0 && (
            <>
              <div className="mt-2 border-t border-line px-2.5 pb-1.5 pt-3 text-[10px] font-semibold uppercase tracking-wider text-ink-muted dark:border-dark-border">
                Knowledge Hub Matches
              </div>
              {kbItems.map((k) => (
                <button
                  key={k.id}
                  onClick={() => {
                    onNavigate("knowledge");
                    onClose();
                  }}
                  className="flex w-full items-start gap-2.5 rounded-lg px-3 py-2 text-left transition-colors hover:bg-surface-secondary dark:hover:bg-dark-secondary"
                >
                  <BookOpen className="mt-0.5 h-4 w-4 shrink-0 text-solar-teal" />
                  <div className="min-w-0">
                    <div className="truncate text-xs font-semibold text-ink dark:text-white">{k.title}</div>
                    <div className="truncate text-[11px] text-ink-secondary dark:text-slate-400">{k.source_name}</div>
                  </div>
                </button>
              ))}
            </>
          )}
        </div>

        <div className="flex items-center justify-between border-t border-line bg-surface-secondary/50 px-4 py-2 text-[11px] text-ink-muted dark:border-dark-border dark:bg-dark-secondary/50">
          <span className="inline-flex items-center gap-1">
            <CornerDownLeft className="h-3 w-3" /> Open first match
          </span>
          <span>Scope: Pages &amp; Knowledge Hub · Esc to close</span>
        </div>
      </div>
    </div>
  );
}
