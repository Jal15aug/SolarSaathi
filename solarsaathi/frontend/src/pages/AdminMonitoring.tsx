import React, { useEffect, useState } from "react";
import { CheckCircle2, Database, FileCheck2, Lock, RefreshCw, Server, Shield } from "lucide-react";
import {
  Badge,
  Button,
  Card,
  ErrorBanner,
  LoadingState,
  PageHeader,
  ServiceStatusDot,
  StatCard,
  Tabs,
  useToast,
} from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useLang } from "../context/LangContext";
import { api } from "../lib/api";

export default function AdminMonitoring() {
  const { push } = useToast();
  const { t } = useLang();
  const { user, serverClaims, openAuthModal } = useAuth();
  const [tab, setTab] = useState<"health" | "policies" | "knowledge" | "logs">("health");
  const [data, setData] = useState<any>(null);
  const [policies, setPolicies] = useState<any[]>([]);
  const [auditLog, setAuditLog] = useState<any[]>([]);
  const [reloading, setReloading] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const load = () => {
    setErr(null);
    api.adminStatus().then(setData).catch((e) => setErr(e.message));
    api.policies().then((r) => setPolicies(r.policies)).catch(() => {});
  };

  useEffect(() => {
    load();
  }, [serverClaims?.is_admin]);

  useEffect(() => {
    if (serverClaims?.is_admin) {
      api.adminPolicies().then((r) => {
        setPolicies(r.policies);
        setAuditLog(r.audit_log);
      }).catch(() => {});
    }
  }, [serverClaims?.is_admin]);

  const reloadCaches = async () => {
    setReloading(true);
    setErr(null);
    try {
      const body = await api.adminReloadCaches();
      push(body.message || "Metrics cache cleared.");
      load();
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setReloading(false);
    }
  };

  const transitionPolicy = async (id: number, status: string) => {
    let note = "Updated via Admin Operations Centre";
    if (status === "verified" || status === "published") {
      const entered = window.prompt(t.admin.approvePrompt, "Verified against official source URL");
      if (!entered || !entered.trim()) return;
      note = entered.trim();
    }
    try {
      await api.adminTransitionPolicy(id, status, note);
      push(`Policy #${id} → ${status}`);
      const r = await api.adminPolicies();
      setPolicies(r.policies);
      setAuditLog(r.audit_log);
    } catch (e: any) {
      setErr(e.message);
    }
  };

  if (err && !data) return <ErrorBanner message={err} onRetry={load} />;
  if (!data) return <LoadingState label={t.common.loading} />;

  const s = data.system;
  const rd = data.readiness;
  const m = data.monitoring;
  const isAdmin = Boolean(data.admin_authorized);

  return (
    <div className="space-y-6">
      <PageHeader
        title={t.admin.title}
        subtitle={t.admin.subtitle}
        badge={rd?.ready ? "READY" : "DEGRADED"}
        badgeVariant={rd?.ready ? "ml" : "error"}
        actions={
          <Button variant="secondary" size="sm" onClick={load}>
            <RefreshCw className="h-3.5 w-3.5" /> {t.common.refresh}
          </Button>
        }
      />
      {err && <ErrorBanner message={err} />}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="API Status" value={s.api_status.toUpperCase()} sub={`Avg latency ${m.counts.avg_latency_ms} ms`} icon={<Server className="h-4 w-4" />} accent="green" />
        <StatCard label="Logged Requests" value={String(m.counts.requests)} sub={`${m.counts.errors} errors recorded`} icon={<Database className="h-4 w-4" />} accent="navy" />
        <StatCard label="Active Policies" value={`${s.policy_published_count ?? 5}`} sub={`${s.policy_registry_count ?? 5} total versioned`} icon={<FileCheck2 className="h-4 w-4" />} accent="teal" />
        <StatCard label="Model Size" value={`${s.model.size_mb} MB`} sub={`${s.model.feature_count} features · ${s.model.version.toUpperCase()}`} icon={<CheckCircle2 className="h-4 w-4" />} accent="amber" />
      </div>

      <Tabs
        items={[
          { id: "health", label: t.admin.tabHealth },
          { id: "policies", label: t.admin.tabPolicies },
          { id: "knowledge", label: t.admin.tabKnowledge },
          { id: "logs", label: isAdmin ? t.admin.tabLogs : t.admin.tabLogsLocked },
        ]}
        active={tab}
        onChange={setTab}
      />

      {tab === "health" && (
        <div className="space-y-5">
          {rd?.checks && (
            <Card className="p-5">
              <h3 className="mb-3 text-[15px] font-semibold text-ink dark:text-white">{t.admin.readinessMatrix}</h3>
              <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
                {rd.checks.map((c: any) => (
                  <div key={c.key} className="flex items-center justify-between gap-2 rounded-xl border border-line px-3.5 py-2.5 dark:border-dark-border">
                    <div className="min-w-0">
                      <div className="truncate text-xs font-semibold text-ink dark:text-white">{c.label}</div>
                      <div className="truncate text-[11px] text-ink-muted">{c.detail}</div>
                    </div>
                    <ServiceStatusDot status={c.status} label={c.status === "available" ? t.common.available : c.status === "warning" ? t.common.warning : t.common.unavailable} />
                  </div>
                ))}
              </div>
            </Card>
          )}

          <Card className="p-5">
            <div className="mb-3 flex items-center gap-2">
              <Lock className="h-4 w-4 text-solar-amber" />
              <h3 className="text-[15px] font-semibold text-ink dark:text-white">{t.admin.protectedControls}</h3>
            </div>
            <p className="text-xs leading-relaxed text-ink-secondary dark:text-slate-300">{s.privacy.auth_note}</p>
            <div className="mt-3 rounded-lg border border-line bg-surface-secondary/50 p-2.5 text-xs dark:border-dark-border dark:bg-dark-secondary">
              {user ? (
                <span>
                  Signed in as <strong>{user.email}</strong> · Role: <Badge variant={isAdmin ? "ml" : "neutral"}>{data.role}</Badge>
                </span>
              ) : (
                <button onClick={openAuthModal} className="font-semibold text-solar-teal hover:underline">
                  Sign in with Firebase to verify Admin role →
                </button>
              )}
            </div>
            <div className="mt-4 flex flex-wrap gap-2">
              <Button variant="secondary" size="sm" loading={reloading} disabled={!isAdmin} onClick={reloadCaches}>
                {t.admin.reloadCache}
              </Button>
              <Button variant="destructive" size="sm" disabled>
                Replace Model (Disabled in MVP)
              </Button>
            </div>
          </Card>
        </div>
      )}

      {tab === "policies" && (
        <div className="space-y-5">
          <Card className="overflow-hidden">
            <div className="border-b border-line px-5 py-3.5 dark:border-dark-border">
              <h3 className="text-[15px] font-semibold text-ink dark:text-white">{t.admin.policyTitle}</h3>
              <p className="text-xs text-ink-secondary dark:text-slate-400">{t.admin.policySub}</p>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-surface-secondary/70 text-[10.5px] uppercase text-ink-muted dark:bg-dark-secondary">
                  <tr>
                    <th className="px-4 py-2.5">Policy &amp; Official Reference</th>
                    <th>Category</th>
                    <th>Version</th>
                    <th>Published / Effective</th>
                    <th>Source Verification</th>
                    <th>Status</th>
                    {isAdmin && <th>Actions</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-line dark:divide-dark-border">
                  {policies.map((p) => {
                    const vs = p.verification_status || "portal_reference_only";
                    const vsVariant =
                      vs === "directly_verified" || vs === "verified_official_page"
                        ? "ml"
                        : vs === "pending_official_order"
                        ? "error"
                        : "warning";
                    const vsLabel =
                      vs === "directly_verified"
                        ? "Direct PDF Verified"
                        : vs === "verified_official_page"
                        ? "Official Page Verified"
                        : vs === "pending_official_order"
                        ? "Pending Official Order"
                        : "Portal Ref Only";
                    return (
                      <tr key={p.id}>
                        <td className="max-w-[340px] px-4 py-2.5">
                          <div className="font-semibold text-ink dark:text-white">{p.title}</div>
                          <div className="text-[11px] text-ink-muted">{p.publisher}</div>
                          {p.page_ref && (
                            <div className="mt-0.5 text-[10.5px] leading-snug text-ink-secondary dark:text-slate-400">
                              Ref: {p.page_ref}
                            </div>
                          )}
                          {p.source_url && (
                            <a
                              href={p.source_url}
                              target="_blank"
                              rel="noreferrer"
                              className="mt-0.5 inline-block text-[10.5px] font-medium text-solar-teal hover:underline"
                            >
                              {p.source_type === "direct_pdf"
                                ? "Direct PDF"
                                : p.source_type === "direct_document_page"
                                ? "Official Scheme/DB Page"
                                : "Portal Homepage (not direct PDF)"}{" "}
                              ↗
                            </a>
                          )}
                        </td>
                        <td>{p.category}</td>
                        <td className="font-mono">v{p.version}</td>
                        <td className="font-mono text-[11px]">
                          <div>Pub: {p.publication_date || "—"}</div>
                          <div className="text-ink-muted">
                            {p.effective_from}
                            {p.effective_until ? ` → ${p.effective_until}` : " → open"}
                          </div>
                        </td>
                        <td>
                          <Badge variant={vsVariant}>{vsLabel}</Badge>
                          <div className="mt-0.5 font-mono text-[10px] text-ink-muted">
                            Checked {p.last_verified}
                          </div>
                        </td>
                        <td>
                          <Badge variant={p.is_currently_effective ? "ml" : p.status === "archived" || p.status === "expired" ? "neutral" : "warning"}>
                            {p.status}{p.is_expired_by_date && p.status === "published" ? " (expired date)" : ""}
                          </Badge>
                        </td>
                        {isAdmin && (
                          <td className="pr-3">
                            <div className="flex flex-wrap gap-1">
                              {(p.allowed_next_statuses ?? []).map((st: string) => (
                                <Button
                                  key={st}
                                  variant={st === "archived" ? "tertiary" : "secondary"}
                                  size="sm"
                                  onClick={() => transitionPolicy(p.id, st)}
                                >
                                  {st}
                                </Button>
                              ))}
                            </div>
                          </td>
                        )}
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </Card>

          {isAdmin && auditLog.length > 0 && (
            <Card className="p-5">
              <h3 className="mb-2 text-sm font-semibold text-ink dark:text-white">{t.admin.auditTitle}</h3>
              <div className="max-h-48 space-y-1.5 overflow-y-auto text-xs font-mono">
                {auditLog.map((a) => (
                  <div key={a.id} className="flex flex-wrap justify-between gap-2 border-b border-line pb-1 dark:border-dark-border">
                    <span>{a.policy_key} · <strong>{a.action}</strong> ({a.actor})</span>
                    <span className="text-ink-muted">{a.created_at.slice(0, 19).replace("T", " ")}</span>
                  </div>
                ))}
              </div>
            </Card>
          )}
        </div>
      )}

      {tab === "knowledge" && (
        <Card className="overflow-hidden">
          <div className="border-b border-line px-5 py-3.5 dark:border-dark-border">
            <h3 className="text-[15px] font-semibold text-ink dark:text-white">{t.admin.knowledgeStatus}</h3>
          </div>
          <table className="w-full text-left text-xs">
            <thead className="bg-surface-secondary/70 text-[10.5px] uppercase text-ink-muted dark:bg-dark-secondary">
              <tr><th className="px-4 py-2.5">Title</th><th>Category</th><th>Verified</th><th>Status</th></tr>
            </thead>
            <tbody className="divide-y divide-line dark:divide-dark-border">
              {(s.knowledge_docs ?? []).map((d: any) => (
                <tr key={d.id}>
                  <td className="px-4 py-2.5 font-medium text-ink dark:text-white">{d.title}</td>
                  <td className="text-ink-secondary dark:text-slate-400">{d.category}</td>
                  <td className="font-mono text-ink-muted">{d.last_verified}</td>
                  <td><Badge variant="ml">{d.status}</Badge></td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}

      {tab === "logs" && (
        m.logs_redacted ? (
          <Card className="p-6 text-center space-y-3">
            <Shield className="mx-auto h-7 w-7 text-solar-amber" />
            <h3 className="text-sm font-bold text-ink dark:text-white">{t.admin.logsLockedTitle}</h3>
            <p className="mx-auto max-w-md text-xs text-ink-secondary dark:text-slate-400">
              {t.admin.logsLockedDesc} ({m.counts.requests} requests, {m.counts.errors} errors)
            </p>
            {!user && <Button size="sm" onClick={openAuthModal}>{t.common.signIn}</Button>}
          </Card>
        ) : (
          <div className="grid gap-5 xl:grid-cols-2">
            <Card className="p-5">
              <h3 className="mb-3 text-[15px] font-semibold text-ink dark:text-white">{t.admin.recentReqs}</h3>
              <div className="max-h-64 overflow-y-auto">
                <table className="w-full text-left text-[11.5px]">
                  <thead className="border-b border-line text-[10.5px] uppercase text-ink-muted dark:border-dark-border">
                    <tr><th className="py-1.5">Method</th><th>Path</th><th>Status</th><th>ms</th></tr>
                  </thead>
                  <tbody className="divide-y divide-line font-mono tabular-nums dark:divide-dark-border">
                    {m.recent_requests.map((r: any) => (
                      <tr key={r.id}><td className="py-1.5 font-semibold">{r.method}</td><td className="text-ink-secondary dark:text-slate-400">{r.path}</td><td className={r.status_code < 400 ? "text-solar-green" : "text-status-error"}>{r.status_code}</td><td>{r.duration_ms}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
            <Card className="p-5">
              <h3 className="mb-3 text-[15px] font-semibold text-ink dark:text-white">{t.admin.recentErrs}</h3>
              {m.recent_errors.length === 0 ? (
                <div className="rounded-xl border border-solar-green/30 bg-solar-green/[0.06] p-6 text-center text-xs text-solar-green dark:text-emerald-300">{t.admin.noErrors}</div>
              ) : (
                <div className="max-h-64 space-y-2 overflow-y-auto">
                  {m.recent_errors.map((e: any) => (
                    <div key={e.id} className="rounded-xl border border-status-error/30 bg-status-error/[0.06] p-3 text-xs text-status-error dark:text-red-300">
                      <div className="font-mono font-bold">{e.error_type} · {e.path}</div>
                      <div className="mt-0.5 text-[11px]">{e.message}</div>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>
        )
      )}
    </div>
  );
}
