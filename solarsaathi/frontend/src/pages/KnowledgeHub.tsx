import React, { useEffect, useState } from "react";
import { BookOpen, Calendar, CheckCircle2, ExternalLink, Search } from "lucide-react";
import { Badge, Button, Card, Drawer, EmptyState, ErrorBanner, PageHeader } from "../components/ui";
import { useLang } from "../context/LangContext";
import { api } from "../lib/api";
import type { KnowledgeItem } from "../lib/types";

export default function KnowledgeHub() {
  const { t } = useLang();
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("all");
  const [categories, setCategories] = useState<string[]>([]);
  const [items, setItems] = useState<KnowledgeItem[]>([]);
  const [selected, setSelected] = useState<KnowledgeItem | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    const t = setTimeout(() => {
      api
        .knowledge(query, category)
        .then((res) => {
          setCategories(res.categories);
          setItems(res.items);
        })
        .catch((e) => setErr(e.message));
    }, 120);
    return () => clearTimeout(t);
  }, [query, category]);

  return (
    <div className="space-y-6">
      <PageHeader
        title={t.knowledge.title}
        subtitle={t.knowledge.subtitle}
        badge={t.common.actualBadge}
        badgeVariant="actual"
      />
      {err && <ErrorBanner message={err} />}

      {/* Search & Category Filter */}
      <Card className="p-4 space-y-3">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-ink-muted" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t.knowledge.searchPlaceholder}
            className="h-10 w-full rounded-[10px] border border-line bg-surface-secondary/40 pl-9 pr-3 text-sm text-ink focus:border-solar-teal focus:bg-white focus:outline-none dark:border-dark-border dark:bg-dark-secondary dark:text-white"
          />
        </div>
        <div className="flex flex-wrap gap-1.5">
          <button
            onClick={() => setCategory("all")}
            className={`rounded-full border px-3 py-1 text-xs font-semibold ${
              category === "all" ? "border-navy-900 bg-navy-900 text-white dark:border-solar-amber dark:bg-solar-amber dark:text-navy-950" : "border-line text-ink-secondary dark:border-dark-border dark:text-slate-300"
            }`}
          >
            {t.knowledge.allCategories}
          </button>
          {categories.map((c) => (
            <button
              key={c}
              onClick={() => setCategory(c)}
              className={`rounded-full border px-3 py-1 text-xs font-semibold ${
                category === c ? "border-solar-teal bg-solar-teal/15 text-solar-teal dark:text-teal-300" : "border-line text-ink-secondary hover:bg-surface-secondary dark:border-dark-border dark:text-slate-300"
              }`}
            >
              {c}
            </button>
          ))}
        </div>
      </Card>

      {items.length === 0 ? (
        <EmptyState
          title={t.knowledge.emptyTitle}
          description={t.knowledge.emptyDesc}
          action={<Button variant="secondary" size="sm" onClick={() => { setQuery(""); setCategory("all"); }}>{t.knowledge.resetFilters}</Button>}
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {items.map((item) => (
            <Card key={item.id} interactive onClick={() => setSelected(item)} className="flex flex-col p-5">
              <div className="mb-2.5 flex items-center justify-between gap-2">
                <Badge variant="ml">{item.category}</Badge>
                <span className="inline-flex items-center gap-1 text-[11px] font-medium text-solar-green">
                  <CheckCircle2 className="h-3 w-3" /> {item.verification_status ?? "Verified"}
                </span>
              </div>
              <h3 className="text-[15px] font-semibold leading-snug text-ink dark:text-white">{item.title}</h3>
              <p className="mt-2 flex-1 text-xs leading-relaxed text-ink-secondary dark:text-slate-400">{item.summary}</p>
              <div className="mt-4 flex items-center justify-between border-t border-line pt-3 text-[11px] text-ink-muted dark:border-dark-border">
                <span className="truncate">{item.doc_type ?? "Reference"}</span>
                <span className="inline-flex shrink-0 items-center gap-1"><Calendar className="h-3 w-3" /> {item.last_verified}</span>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Drawer
        open={Boolean(selected)}
        title={selected?.title ?? ""}
        subtitle={selected ? `${selected.publisher ?? selected.source_name} · ${selected.doc_type ?? "Reference"}` : ""}
        onClose={() => setSelected(null)}
      >
        {selected && (
          <div className="space-y-4 text-sm">
            <div className="flex flex-wrap gap-2">
              <Badge variant="ml">{selected.category}</Badge>
              <Badge variant="actual"><CheckCircle2 className="h-3 w-3" /> {selected.verification_status ?? "Verified"}</Badge>
              <Badge variant="neutral">Verified {selected.last_verified}</Badge>
            </div>
            <p className="leading-relaxed text-ink-secondary dark:text-slate-300">{selected.summary}</p>
            <div className="rounded-xl border border-line bg-surface-secondary/40 p-4 dark:border-dark-border dark:bg-dark-secondary/40">
              <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-ink-muted">
                <BookOpen className="h-3.5 w-3.5" /> {t.knowledge.verifiedPoints}
              </div>
              <ul className="list-disc space-y-1.5 pl-4 text-[13px] text-ink dark:text-slate-200">
                {selected.details.map((d, i) => <li key={i}>{d}</li>)}
              </ul>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {selected.tags.map((tag) => (
                <span key={tag} className="rounded-md bg-surface-secondary px-2 py-0.5 font-mono text-[11px] text-ink-secondary dark:bg-dark-secondary dark:text-slate-300">
                  #{tag}
                </span>
              ))}
            </div>
            <a
              href={selected.source_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex h-10 items-center gap-2 rounded-[10px] bg-navy-900 px-4 text-xs font-semibold text-white hover:bg-navy-800 dark:bg-solar-amber dark:text-navy-950"
            >
              {t.knowledge.openSource} ({selected.source_name}) <ExternalLink className="h-3.5 w-3.5" />
            </a>
          </div>
        )}
      </Drawer>
    </div>
  );
}
