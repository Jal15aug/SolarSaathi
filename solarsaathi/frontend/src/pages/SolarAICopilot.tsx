import React, { useEffect, useState } from "react";
import {
  Bot,
  Copy,
  ExternalLink,
  MessageSquarePlus,
  Search,
  Send,
  ThumbsDown,
  ThumbsUp,
  Trash2,
  User,
} from "lucide-react";
import { Badge, Button, Card, ErrorBanner, PageHeader, useToast } from "../components/ui";
import { useDemo } from "../context/DemoContext";
import { useLang } from "../context/LangContext";
import { api } from "../lib/api";
import { formatINR } from "../lib/format";
import type { Lang, PageId } from "../lib/i18n";
import type { AdvisorResult, ChatMessage, CopilotSession, ReadinessResponse } from "../lib/types";

function renderInline(text: string): React.ReactNode[] {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return (
        <strong key={idx} className="font-semibold text-ink dark:text-white">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
      return (
        <code
          key={idx}
          className="rounded bg-slate-200/70 px-1 py-0.5 font-mono text-[11.5px] dark:bg-slate-700/70"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

function FormattedMessage({ content, isUser }: { content: string; isUser: boolean }) {
  if (isUser) {
    return <div className="whitespace-pre-wrap">{content}</div>;
  }
  const blocks = content.replace(/\r\n/g, "\n").split(/\n{2,}/);
  return (
    <div className="space-y-2.5">
      {blocks.map((block, bIdx) => {
        const lines = block.split("\n").filter((l) => l.trim().length > 0);
        if (lines.length === 0) return null;

        const isBullet = lines.every((l) => /^\s*(?:[-*•])\s+/.test(l));
        if (isBullet) {
          return (
            <ul key={bIdx} className="list-disc space-y-1 pl-5">
              {lines.map((l, li) => (
                <li key={li}>{renderInline(l.replace(/^\s*(?:[-*•])\s+/, ""))}</li>
              ))}
            </ul>
          );
        }

        const isOrdered = lines.every((l) => /^\s*\d+[.)]\s+/.test(l));
        if (isOrdered) {
          return (
            <ol key={bIdx} className="list-decimal space-y-1 pl-5">
              {lines.map((l, li) => (
                <li key={li}>{renderInline(l.replace(/^\s*\d+[.)]\s+/, ""))}</li>
              ))}
            </ol>
          );
        }

        return (
          <div key={bIdx} className="space-y-1">
            {lines.map((line, li) => {
              const heading = line.match(/^#{1,3}\s+(.*)$/);
              if (heading) {
                return (
                  <h4 key={li} className="pt-0.5 text-[13.5px] font-bold text-ink dark:text-white">
                    {renderInline(heading[1])}
                  </h4>
                );
              }
              if (/^\s*(?:[-*•])\s+/.test(line)) {
                return (
                  <div key={li} className="flex gap-2 pl-1">
                    <span className="mt-[2px] text-solar-teal">•</span>
                    <span>{renderInline(line.replace(/^\s*(?:[-*•])\s+/, ""))}</span>
                  </div>
                );
              }
              return (
                <p key={li} className="leading-relaxed">
                  {renderInline(line)}
                </p>
              );
            })}
          </div>
        );
      })}
    </div>
  );
}

export default function SolarAICopilot({
  advisorResult,
  onNavigate,
  lang,
}: {
  advisorResult: AdvisorResult | null;
  onNavigate: (id: PageId) => void;
  lang: Lang;
}) {
  const { push } = useToast();
  const { t } = useLang();
  const { demoMode, demoBundle } = useDemo();
  const [viewingDemoThread, setViewingDemoThread] = useState<string | null>(null);
  const [sessions, setSessions] = useState<CopilotSession[]>([]);
  const [sessionSearch, setSessionSearch] = useState("");
  const [sessionId, setSessionId] = useState("session-default");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<Record<number, "up" | "down">>({});
  const [readiness, setReadiness] = useState<ReadinessResponse | null>(null);

  const loadSessions = () => {
    api.copilotSessions().then((r) => setSessions(r.sessions)).catch(() => {});
  };

  useEffect(() => {
    loadSessions();
    api.ready().then(setReadiness).catch(() => {});
  }, []);

  useEffect(() => {
    if (viewingDemoThread) return;
    api
      .copilotHistory(sessionId)
      .then((res) => setMessages(res.messages))
      .catch(() => setMessages([]));
  }, [sessionId, viewingDemoThread]);

  const startNew = () => {
    const id = `chat-${Date.now().toString(36)}`;
    setViewingDemoThread(null);
    setSessionId(id);
    setMessages([]);
    setErr(null);
  };

  const deleteSession = async (id: string) => {
    await api.copilotClear(id).catch(() => {});
    if (id === sessionId) setMessages([]);
    loadSessions();
    push("Conversation cleared.");
  };

  const renameSession = async (id: string, currentTitle: string) => {
    const next = window.prompt("Rename conversation:", currentTitle);
    if (!next || !next.trim()) return;
    await api.copilotRename(id, next.trim()).catch(() => {});
    loadSessions();
    push("Conversation renamed.");
  };

  const submitFeedback = async (idx: number, rating: "up" | "down") => {
    setFeedback((f) => ({ ...f, [idx]: rating }));
    await api.copilotFeedback({ session_id: sessionId, message_index: idx, rating }).catch(() => {});
    push(rating === "up" ? "Feedback saved (helpful)." : "Feedback saved (needs review).");
  };

  const send = async (text: string) => {
    const q = text.trim();
    if (!q || sending) return;
    setViewingDemoThread(null);
    setSending(true);
    setErr(null);
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: q }]);
    try {
      const res = await api.copilotChat({
        session_id: sessionId,
        question: q,
        advisor_result: advisorResult,
        lang,
      });
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.reply,
          mode: res.mode,
          provider: res.provider,
          citations: res.citations,
          tools_used: res.tools_used,
          tool_outputs: res.tool_outputs,
        },
      ]);
      loadSessions();
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setSending(false);
    }
  };

  const filteredSessions = sessions.filter((s) =>
    !sessionSearch.trim() ? true : s.title.toLowerCase().includes(sessionSearch.trim().toLowerCase())
  );

  const latestCitations = [...messages].reverse().find((m) => m.citations && m.citations.length > 0)?.citations ?? [];

  return (
    <div className="space-y-5">
      <PageHeader
        title={t.copilot.title}
        subtitle={t.copilot.subtitle}
        badge={readiness?.llm_provider === "cloud_llm" ? "Cloud LLM (Grounded)" : "Offline TF-IDF + Tools"}
        badgeVariant="ai"
        actions={
          <Button variant="secondary" size="sm" onClick={startNew}>
            <MessageSquarePlus className="h-3.5 w-3.5" /> {t.copilot.newChat}
          </Button>
        }
      />

      {err && <ErrorBanner message={err} />}

      {/* 3-Pane Desktop Layout */}
      <div className="grid gap-4 lg:grid-cols-12">
        {/* Left: Conversation History */}
        <Card className="flex flex-col p-3 lg:col-span-3 lg:h-[600px]">
          <Button variant="secondary" size="sm" onClick={startNew} className="mb-2.5 w-full">
            <MessageSquarePlus className="h-3.5 w-3.5" /> {t.copilot.newChat}
          </Button>
          <div className="relative mb-2.5">
            <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-ink-muted" />
            <input
              value={sessionSearch}
              onChange={(e) => setSessionSearch(e.target.value)}
              placeholder={t.copilot.searchSessions}
              className="h-8 w-full rounded-lg border border-line bg-surface-secondary/50 pl-8 pr-2 text-xs text-ink focus:border-solar-teal focus:outline-none dark:border-dark-border dark:bg-dark-secondary dark:text-white"
            />
          </div>
          <div className="flex-1 space-y-1 overflow-y-auto">
            {demoMode && demoBundle?.sample_copilot_conversations?.length > 0 && (
              <div className="mb-3 space-y-1 border-b border-solar-amber/40 pb-2.5">
                <div className="px-2 text-[10px] font-bold uppercase tracking-wider text-[#9A6008] dark:text-solar-yellow">
                  Synthetic Demo (Read-Only)
                </div>
                {demoBundle.sample_copilot_conversations.map((dc: any) => (
                  <button
                    key={dc.session_id}
                    onClick={() => {
                      setViewingDemoThread(dc.session_id);
                      setMessages(dc.messages);
                    }}
                    className={`w-full rounded-lg border px-2.5 py-1.5 text-left text-[11px] font-medium transition-colors ${
                      viewingDemoThread === dc.session_id
                        ? "border-solar-amber bg-solar-amber/20 text-ink dark:text-white"
                        : "border-solar-amber/35 bg-solar-amber/[0.06] text-[#7A4B05] hover:bg-solar-amber/15 dark:text-amber-100"
                    }`}
                  >
                    <div className="truncate">{dc.title}</div>
                  </button>
                ))}
              </div>
            )}
            {filteredSessions.length === 0 ? (
              <p className="px-2 py-4 text-center text-[11px] text-ink-muted">{t.copilot.noSessions}</p>
            ) : (
              filteredSessions.map((s) => (
                <div
                  key={s.session_id}
                  className={`group flex items-center justify-between gap-1 rounded-lg px-2.5 py-2 text-xs transition-colors ${
                    s.session_id === sessionId
                      ? "bg-navy-900 text-white dark:bg-solar-amber dark:text-navy-950"
                      : "text-ink-secondary hover:bg-surface-secondary dark:text-slate-300 dark:hover:bg-dark-secondary"
                  }`}
                >
                  <button
                    onClick={() => setSessionId(s.session_id)}
                    onDoubleClick={() => renameSession(s.session_id, s.title)}
                    title="Double-click to rename"
                    className="min-w-0 flex-1 text-left"
                  >
                    <div className="truncate font-medium">{s.title}</div>
                    <div className="text-[10px] opacity-70">{s.message_count} msgs</div>
                  </button>
                  <button
                    onClick={() => deleteSession(s.session_id)}
                    aria-label="Delete conversation"
                    className="shrink-0 rounded p-1 opacity-60 hover:opacity-100"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>
        </Card>

        {/* Center: Chat Stream */}
        <Card className="flex h-[600px] flex-col overflow-hidden lg:col-span-6">
          <div className="flex-1 space-y-4 overflow-y-auto p-5">
            {messages.length === 0 ? (
              <div className="flex h-full flex-col items-center justify-center text-center">
                <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-navy-900 text-solar-amber">
                  <Bot className="h-6 w-6" />
                </div>
                <h2 className="text-lg font-bold text-ink dark:text-white">{t.copilot.welcomeTitle}</h2>
                <p className="mt-1 max-w-md text-xs text-ink-secondary dark:text-slate-400">
                  {t.copilot.welcomeDesc}
                </p>
                <div className="mt-5 grid w-full gap-2 sm:grid-cols-2">
                  {t.copilot.prompts.map((p) => (
                    <button
                      key={p}
                      onClick={() => send(p)}
                      className="rounded-xl border border-line bg-surface-secondary/40 px-3 py-2.5 text-left text-xs font-medium text-ink transition-colors hover:border-solar-teal hover:bg-white dark:border-dark-border dark:bg-dark-secondary dark:text-slate-200"
                    >
                      {p}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((m, i) => (
                <div key={i} className={`flex gap-2.5 ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                  {m.role === "assistant" && (
                    <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-navy-900 text-solar-amber">
                      <Bot className="h-4 w-4" />
                    </div>
                  )}
                  <div
                    className={`max-w-[88%] rounded-2xl px-4 py-3 text-[13px] leading-relaxed ${
                      m.role === "user"
                        ? "bg-navy-900 text-white dark:bg-solar-amber dark:text-navy-950"
                        : "border border-line bg-surface-secondary/45 text-ink dark:border-dark-border dark:bg-dark-secondary dark:text-slate-100"
                    }`}
                  >
                    <FormattedMessage content={m.content} isUser={m.role === "user"} />

                    {/* Structured Tool Output Cards */}
                    {m.tool_outputs?.sizing && (
                      <div className="mt-3 grid grid-cols-3 gap-2 rounded-xl border border-line bg-white p-2.5 text-xs tabular-nums dark:border-dark-border dark:bg-dark-surface">
                        <div><div className="text-[10px] text-ink-muted">Size</div><div className="font-mono font-bold">{m.tool_outputs.sizing.capacity_kw} kW</div></div>
                        <div><div className="text-[10px] text-ink-muted">Est. Gen</div><div className="font-mono font-bold text-solar-green">{m.tool_outputs.sizing.est_monthly_gen_kwh} kWh</div></div>
                        <div><div className="text-[10px] text-ink-muted">Offset</div><div className="font-mono font-bold">{m.tool_outputs.sizing.bill_coverage_pct}%</div></div>
                      </div>
                    )}
                    {m.tool_outputs?.savings && (
                      <div className="mt-2 grid grid-cols-3 gap-2 rounded-xl border border-solar-green/25 bg-solar-green/[0.06] p-2.5 text-xs tabular-nums">
                        <div><div className="text-[10px] text-ink-muted">Savings/mo</div><div className="font-mono font-bold text-solar-green">{formatINR(m.tool_outputs.savings.monthly_savings_inr)}</div></div>
                        <div><div className="text-[10px] text-ink-muted">Net Cost</div><div className="font-mono font-bold">{formatINR(m.tool_outputs.savings.net_cost_inr)}</div></div>
                        <div><div className="text-[10px] text-ink-muted">Payback</div><div className="font-mono font-bold">{m.tool_outputs.savings.payback_years ?? "—"} yrs</div></div>
                      </div>
                    )}
                    {m.tool_outputs?.ml_metrics && (
                      <div className="mt-2 grid grid-cols-3 gap-2 rounded-xl border border-solar-teal/25 bg-solar-teal/[0.06] p-2.5 text-xs tabular-nums">
                        <div><div className="text-[10px] text-ink-muted">CV WAPE</div><div className="font-mono font-bold">{m.tool_outputs.ml_metrics.cv_wape_pct}%</div></div>
                        <div><div className="text-[10px] text-ink-muted">Val WAPE</div><div className="font-mono font-bold text-solar-teal">{m.tool_outputs.ml_metrics.val_wape_pct}%</div></div>
                        <div><div className="text-[10px] text-ink-muted">Val R²</div><div className="font-mono font-bold">{m.tool_outputs.ml_metrics.val_r2}</div></div>
                      </div>
                    )}

                    {m.citations && m.citations.length > 0 && (
                      <div className="mt-2.5 flex flex-wrap gap-1.5 border-t border-line pt-2 dark:border-dark-border">
                        {m.citations.map((c, ci) => (
                          <a
                            key={ci}
                            href={c.source_url}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1 rounded-full border border-solar-teal/30 bg-white px-2 py-0.5 text-[10.5px] font-medium text-solar-teal hover:underline dark:bg-dark-surface dark:text-teal-300"
                          >
                            {c.source_name} <ExternalLink className="h-2.5 w-2.5" />
                          </a>
                        ))}
                      </div>
                    )}

                    {m.role === "assistant" && (
                      <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[10.5px] text-ink-muted">
                        <span>
  {m.provider === "cloud_llm"
    ? m.mode?.includes("unverified")
      ? "General AI Guidance (not Policy Registry verified)"
      : "SolarSaathi Assistant · Verified Guidance"
    : m.mode?.startsWith("Offline Fallback")
      ? "Offline Guidance"
      : "SolarSaathi Assistant"}
</span>
                        <div className="flex items-center gap-1">
                          <button
                            title="Copy response"
                            onClick={() => { navigator.clipboard?.writeText(m.content); push("Copied answer."); }}
                            className="rounded p-1 hover:bg-white dark:hover:bg-dark-surface"
                          >
                            <Copy className="h-3 w-3" />
                          </button>
                          <button
                            title="Helpful"
                            onClick={() => submitFeedback(i, "up")}
                            className={`rounded p-1 hover:bg-white dark:hover:bg-dark-surface ${feedback[i] === "up" ? "text-solar-green" : ""}`}
                          >
                            <ThumbsUp className="h-3 w-3" />
                          </button>
                          <button
                            title="Not helpful"
                            onClick={() => submitFeedback(i, "down")}
                            className={`rounded p-1 hover:bg-white dark:hover:bg-dark-surface ${feedback[i] === "down" ? "text-status-error" : ""}`}
                          >
                            <ThumbsDown className="h-3 w-3" />
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                  {m.role === "user" && (
                    <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-solar-green/15 text-solar-green">
                      <User className="h-4 w-4" />
                    </div>
                  )}
                </div>
              ))
            )}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              send(input);
            }}
            className="flex gap-2 border-t border-line bg-white p-3 dark:border-dark-border dark:bg-dark-surface"
          >
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={t.copilot.placeholder}
              className="h-10 flex-1 rounded-[10px] border border-line bg-surface-secondary/40 px-3.5 text-xs text-ink focus:border-solar-teal focus:bg-white focus:outline-none dark:border-dark-border dark:bg-dark-secondary dark:text-white"
            />
            <Button type="submit" loading={sending} disabled={!input.trim()}>
              <Send className="h-3.5 w-3.5" /> {t.copilot.send}
            </Button>
          </form>
        </Card>

        {/* Right: Context & Grounding Panel */}
        <Card className="space-y-4 p-4 lg:col-span-3 lg:h-[600px] lg:overflow-y-auto">
          <div>
            <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-ink-muted">{t.copilot.contextTitle}</div>
            {advisorResult ? (
              <div className="rounded-xl border border-solar-green/25 bg-solar-green/[0.06] p-3 text-xs space-y-1">
                <div className="font-semibold text-ink dark:text-white">{String(advisorResult.inputs.capacity_kw)} kW · {String(advisorResult.inputs.monthly_consumption_kwh)} kWh/mo</div>
                <div className="text-ink-secondary dark:text-slate-300">Savings: {formatINR(advisorResult.outputs.est_monthly_savings_inr)}/mo</div>
                <div className="text-ink-secondary dark:text-slate-300">CFA: {formatINR(advisorResult.outputs.central_subsidy_inr)}</div>
              </div>
            ) : (
              <div className="rounded-xl border border-dashed border-line p-3 text-xs text-ink-secondary dark:border-dark-border">
                {t.copilot.noAdvisorLoaded}{" "}
                <button onClick={() => onNavigate("advisor")} className="font-semibold text-solar-teal underline">
                  {t.copilot.loadAdvisorLink}
                </button>
              </div>
            )}
          </div>

          <div>
            <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-ink-muted">AI Provider Status</div>
            <div className="rounded-xl border border-line p-3 text-xs space-y-1 dark:border-dark-border">
              <Badge variant={readiness?.llm_provider === "cloud_llm" ? "ml" : "estimate"}>
                {readiness?.llm_provider === "cloud_llm" ? "Cloud LLM Connected" : "Offline Rule-Based RAG"}
              </Badge>
              <p className="pt-1 text-[11px] text-ink-secondary dark:text-slate-400">
                {t.copilot.disclaimer}
              </p>
            </div>
          </div>

          <div>
            <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-ink-muted">{t.copilot.sourcesLabel}</div>
            {latestCitations.length === 0 ? (
              <p className="text-[11px] text-ink-muted">Citations appear here after asking a policy or methodology question.</p>
            ) : (
              <div className="space-y-2">
                {latestCitations.map((c, i) => (
                  <a
                    key={i}
                    href={c.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="block rounded-xl border border-line p-2.5 text-xs hover:border-solar-teal dark:border-dark-border"
                  >
                    <div className="font-semibold text-ink dark:text-white">{c.title}</div>
                    <div className="mt-0.5 text-[10.5px] text-ink-muted">{c.source_name} · Verified {c.last_verified}</div>
                  </a>
                ))}
              </div>
            )}
          </div>

          <div>
            <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-ink-muted">Jump To Tool</div>
            <div className="space-y-1.5">
              <Button variant="secondary" size="sm" className="w-full justify-start" onClick={() => onNavigate("advisor")}>Household Advisor</Button>
              <Button variant="secondary" size="sm" className="w-full justify-start" onClick={() => onNavigate("simulator")}>What-If Simulator</Button>
              <Button variant="secondary" size="sm" className="w-full justify-start" onClick={() => onNavigate("knowledge")}>Knowledge Hub</Button>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
}
