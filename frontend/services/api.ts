import type {
  AgentResponse,
  CaseItem,
  LoginResponse,
  Overview,
  ReportItem,
  RiskResponse,
  Row,
  StudentDetail,
  StudentsPage,
  User,
} from "./types";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
const TOKEN_KEY = "eduflow_token";
const USER_KEY = "eduflow_user";

export class ApiError extends Error {
  status: number;
  details?: unknown;

  constructor(status: number, message: string, details?: unknown) {
    super(message);
    this.status = status;
    this.details = details;
  }
}

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function storeSession(token: string, user: User): void {
  window.localStorage.setItem(TOKEN_KEY, token);
  window.localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearSession(): void {
  window.localStorage.removeItem(TOKEN_KEY);
  window.localStorage.removeItem(USER_KEY);
}

export function getStoredUser(): User | null {
  if (typeof window === "undefined") return null;
  const raw = window.localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as User;
  } catch {
    return null;
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  const token = getStoredToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const response = await fetch(`${API_URL}${path}`, { ...init, headers });
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    let details: unknown;
    try {
      const body = await response.json();
      details = body;
      message = body?.error?.message ?? body?.detail ?? message;
    } catch {
      // keep default message
    }
    if (response.status === 401 && typeof window !== "undefined") {
      clearSession();
    }
    throw new ApiError(response.status, String(message), details);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

function query(params: Record<string, string | number | undefined | null>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") {
      search.set(key, String(value));
    }
  }
  const text = search.toString();
  return text ? `?${text}` : "";
}

export const api = {
  login: (email: string, password: string) =>
    request<LoginResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  me: () => request<User>("/auth/me"),
  health: () => request<Row>("/health"),
  overview: () => request<Overview>("/dashboard/overview"),
  students: (params: {
    search?: string;
    module?: string;
    presentation?: string;
    risk_band?: string;
    page?: number;
    page_size?: number;
  }) => request<StudentsPage>(`/students${query(params)}`),
  atRisk: (limit = 20) => request<Row>(`/students/at-risk?limit=${limit}`),
  student: (id: number) => request<StudentDetail>(`/students/${id}`),
  studentPerformance: (id: number) => request<Row>(`/students/${id}/performance`),
  studentRisk: (id: number) => request<RiskResponse>(`/students/${id}/risk`),
  analyticsPerformance: () => request<Row>("/analytics/academic-performance"),
  analyticsEngagement: () => request<Row>("/analytics/engagement"),
  analyticsDropout: () => request<Row>("/analytics/dropout-risk"),
  chat: (message: string, studentId?: number, sessionId?: string) =>
    request<AgentResponse>("/agents/chat", {
      method: "POST",
      body: JSON.stringify({
        message,
        student_id: studentId ?? null,
        session_id: sessionId ?? null,
      }),
    }),
  executeAgent: (agent: string, requestText: string, studentId?: number) =>
    request<AgentResponse>("/agents/execute", {
      method: "POST",
      body: JSON.stringify({ agent, request: requestText, student_id: studentId ?? null }),
    }),
  cases: (status?: string) =>
    request<{ items: CaseItem[]; total: number }>(`/cases${query({ status })}`),
  runEarlyWarning: (payload: Row = {}) =>
    request<Row>("/workflows/early-warning", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  reviewCase: (id: string, decision: "approved" | "rejected", notes: string) =>
    request<Row>(`/cases/${id}/review`, {
      method: "POST",
      body: JSON.stringify({ decision, notes }),
    }),
  reports: () => request<ReportItem[]>("/reports"),
  generateReport: (payload: {
    report_type: string;
    format: string;
    parameters?: Row;
    title?: string;
  }) =>
    request<ReportItem>("/reports/generate", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  previewReport: (id: string) => request<Row>(`/reports/${id}/preview`),
  downloadReport: async (id: string, filename: string) => {
    const token = getStoredToken();
    const response = await fetch(`${API_URL}/reports/${id}/download`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!response.ok) throw new ApiError(response.status, "Download failed");
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = filename;
    anchor.click();
    URL.revokeObjectURL(url);
  },
};

export { TOKEN_KEY, USER_KEY };
