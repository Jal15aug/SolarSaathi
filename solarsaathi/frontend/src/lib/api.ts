const API_BASE = (import.meta as any).env?.VITE_API_BASE_URL || "/api";

type TokenGetter = () => Promise<string | null> | string | null;
let _tokenGetter: TokenGetter = () => null;

export function setApiTokenProvider(getter: TokenGetter) {
  _tokenGetter = getter;
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function authHeaders(extra?: HeadersInit, isFormData = false): Promise<HeadersInit> {
  const token = await Promise.resolve(_tokenGetter()).catch(() => null);
  const base: Record<string, string> = {};
  if (!isFormData) base["Content-Type"] = "application/json";
  if (token) base["Authorization"] = `Bearer ${token}`;
  if (extra && !(extra instanceof Headers) && !Array.isArray(extra)) {
    return { ...base, ...(extra as Record<string, string>) };
  }
  return base;
}

async function request<T>(path: string, init?: RequestInit, timeoutMs = 25000): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  const isFd = init?.body instanceof FormData;
  try {
    const headers = await authHeaders(init?.headers, isFd);
    const res = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers,
      signal: init?.signal ?? controller.signal,
    });
    if (!res.ok) {
      let detail = `Request failed (${res.status})`;
      try {
        const data = await res.json();
        if (data?.detail) {
          detail = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
        }
      } catch {
        /* ignore JSON parse failure */
      }
      throw new ApiError(detail, res.status);
    }
    return (await res.json()) as T;
  } catch (err: any) {
    if (err?.name === "AbortError") throw new ApiError("Request timed out. Please retry.", 408);
    throw err;
  } finally {
    clearTimeout(timer);
  }
}

async function downloadBlob(path: string): Promise<Blob> {
  const headers = await authHeaders(undefined, true);
  const res = await fetch(`${API_BASE}${path}`, { headers });
  if (!res.ok) throw new ApiError(`Download failed (${res.status})`, res.status);
  return res.blob();
}

export const api = {
  baseUrl: API_BASE,
  downloadBlob,
  health: () => request<{ status: string; app: string; version: string }>("/health"),
  ready: async (): Promise<import("./types").ReadinessResponse> => {
    const res = await fetch(`${API_BASE}/ready`);
    return res.json() as Promise<import("./types").ReadinessResponse>;
  },
  authMe: () => request<any>("/auth/me"),
  overview: () => request<import("./types").OverviewData>("/overview"),
  policies: (category = "all") =>
    request<{ policies: any[] }>(`/policies${category !== "all" ? `?category=${encodeURIComponent(category)}` : ""}`),
  demoBundle: () => request<any>("/demo/bundle"),
  calculateAdvisor: (body: Record<string, unknown>) =>
    request<import("./types").AdvisorResult>("/advisor/calculate", { method: "POST", body: JSON.stringify(body) }),
  peerBenchmark: (circle: string) =>
    request<any>(`/advisor/peer-benchmark?circle=${encodeURIComponent(circle)}`),
  assessmentsList: () => request<{ assessments: any[] }>("/assessments"),
  assessmentsSave: (body: { label: string; payload: Record<string, unknown> }) =>
    request<any>("/assessments", { method: "POST", body: JSON.stringify(body) }),
  adoptionGet: () => request<any>("/adoption/journey"),
  adoptionSave: (body: { stages: any[]; assessment?: any }) =>
    request<any>("/adoption/journey", { method: "PUT", body: JSON.stringify(body) }),
  adoptionReset: () => request<any>("/adoption/journey/reset", { method: "POST" }),
  mlMetrics: () => request<import("./types").ModelMetricsResponse>("/ml/metrics"),
  mlDatasetOverview: () => request<import("./types").DatasetOverview>("/ml/dataset-overview"),
  mlValidation: (modelKey = "pred_solar_gen_kwh") =>
    request<import("./types").ValidationPayload>(`/ml/validation?model_key=${encodeURIComponent(modelKey)}`),
  mlConsumers: () => request<{ consumers: any[] }>("/ml/consumers"),
  mlReplay: (anonId: string) => request<any>(`/ml/replay/${encodeURIComponent(anonId)}`),
  mlPredictSingle: (body: Record<string, unknown>) => request<any>("/ml/predict", { method: "POST", body: JSON.stringify(body) }),
  mlPredictCsv: async (file: File, deduplicate: boolean): Promise<Blob> => {
    const fd = new FormData();
    fd.append("file", file);
    const headers = await authHeaders(undefined, true);
    const res = await fetch(`${API_BASE}/ml/predict-csv?deduplicate=${deduplicate}`, { method: "POST", headers, body: fd });
    if (!res.ok) {
      let detail = `Upload failed (${res.status})`;
      try {
        const d = await res.json();
        if (d?.detail) detail = d.detail;
      } catch {
        /* ignore */
      }
      throw new ApiError(detail, res.status);
    }
    return res.blob();
  },
  discomSummary: (params: { circles?: string[]; split?: string; activeOnly?: boolean; dateFrom?: string; dateTo?: string }) => {
    const qs = new URLSearchParams();
    if (params.circles?.length) params.circles.forEach((c) => qs.append("circles", c));
    if (params.split) qs.set("split", params.split);
    if (params.activeOnly) qs.set("active_only", "true");
    if (params.dateFrom) qs.set("date_from", params.dateFrom);
    if (params.dateTo) qs.set("date_to", params.dateTo);
    return request<any>(`/discom/summary?${qs.toString()}`);
  },
  discomAnomalies: (type: string, circles?: string[]) => {
    const qs = new URLSearchParams({ anomaly_type: type });
    if (circles?.length) circles.forEach((c) => qs.append("circles", c));
    return request<any>(`/discom/anomalies?${qs.toString()}`);
  },
  copilotSessions: () => request<{ sessions: import("./types").CopilotSession[] }>("/copilot/sessions"),
  copilotRename: (sessionId: string, title: string) =>
    request<any>(`/copilot/sessions/${encodeURIComponent(sessionId)}`, { method: "PATCH", body: JSON.stringify({ title }) }),
  copilotFeedback: (body: { session_id: string; message_index: number; rating: "up" | "down"; note?: string }) =>
    request<any>("/copilot/feedback", { method: "POST", body: JSON.stringify(body) }),
  copilotChat: (body: { session_id: string; question: string; advisor_result?: unknown; lang?: string }) =>
    request<any>("/copilot/chat", { method: "POST", body: JSON.stringify(body) }),
  copilotHistory: (sessionId: string) =>
    request<{ session_id: string; messages: import("./types").ChatMessage[] }>(`/copilot/history?session_id=${encodeURIComponent(sessionId)}`),
  copilotClear: (sessionId: string) =>
    request<{ ok: boolean }>(`/copilot/history?session_id=${encodeURIComponent(sessionId)}`, { method: "DELETE" }),
  knowledge: (q = "", category = "all", verificationStatus = "all") => {
    const qs = new URLSearchParams();
    if (q.trim()) qs.set("q", q.trim());
    if (category && category !== "all") qs.set("category", category);
    if (verificationStatus && verificationStatus !== "all") qs.set("verification_status", verificationStatus);
    return request<{ categories: string[]; items: import("./types").KnowledgeItem[] }>(`/knowledge?${qs.toString()}`);
  },
  knowledgeSubmit: (body: Record<string, string>) =>
    request<any>("/knowledge/submit", { method: "POST", body: JSON.stringify(body) }),
  simulatorCompare: (body: Record<string, unknown>) =>
    request<any>("/simulator/compare", { method: "POST", body: JSON.stringify(body) }),
  simulatorSensitivity: (body: Record<string, unknown>) =>
    request<any>("/simulator/sensitivity", { method: "POST", body: JSON.stringify(body) }),
  simulatorScenariosList: () => request<{ scenarios: any[] }>("/simulator/scenarios"),
  simulatorScenariosSave: (body: { name: string; payload: Record<string, unknown>; result: Record<string, unknown> }) =>
    request<{ id: number; name: string }>("/simulator/scenarios", { method: "POST", body: JSON.stringify(body) }),
  simulatorScenariosDelete: (id: number) =>
    request<{ ok: boolean }>(`/simulator/scenarios/${id}`, { method: "DELETE" }),
  reportsList: () => request<{ reports: any[] }>("/reports"),
  reportsGenerate: (body: Record<string, unknown>) =>
    request<any>("/reports/generate", { method: "POST", body: JSON.stringify(body) }),
  adminStatus: () => request<any>("/admin/status"),
  adminPolicies: () => request<{ policies: any[]; audit_log: any[] }>("/admin/policies"),
  adminCreatePolicy: (body: Record<string, unknown>) =>
    request<any>("/admin/policies", { method: "POST", body: JSON.stringify(body) }),
  adminTransitionPolicy: (id: number, status: string, note = "") =>
    request<any>(`/admin/policies/${id}/transition`, { method: "POST", body: JSON.stringify({ status, note }) }),
  adminReviewKnowledge: (id: number, status: "approved" | "rejected") =>
    request<any>(`/admin/knowledge/${id}/review`, { method: "POST", body: JSON.stringify({ status }) }),
  adminReloadCaches: () => request<any>("/admin/reload-caches", { method: "POST" }),
};
