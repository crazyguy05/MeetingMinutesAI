import type {
  MeetingDetail,
  MeetingPublic,
  StructuredSummary,
  TokenResponse,
  User,
} from "./types";

const BASE = import.meta.env.VITE_API_BASE || "/api";
const TOKEN_KEY = "mm_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}
export function setToken(t: string | null) {
  if (t) localStorage.setItem(TOKEN_KEY, t);
  else localStorage.removeItem(TOKEN_KEY);
}

export class ApiError extends Error {
  status: number;
  detail: unknown;
  constructor(status: number, detail: unknown) {
    super(typeof detail === "string" ? detail : JSON.stringify(detail));
    this.status = status;
    this.detail = detail;
  }
}

async function request<T>(
  path: string,
  init: RequestInit = {},
  parse: "json" | "text" | "blob" = "json",
): Promise<T> {
  const headers = new Headers(init.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const res = await fetch(`${BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    let detail: unknown = res.statusText;
    try {
      detail = (await res.json()).detail ?? detail;
    } catch {
      try { detail = await res.text(); } catch { /* ignore */ }
    }
    throw new ApiError(res.status, detail);
  }
  if (parse === "text") return (await res.text()) as T;
  if (parse === "blob") return (await res.blob()) as T;
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const api = {
  signup: (email: string, password: string, name: string) =>
    request<TokenResponse>("/auth/signup", {
      method: "POST",
      body: JSON.stringify({ email, password, name }),
    }),
  login: (email: string, password: string) =>
    request<TokenResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  me: () => request<User>("/auth/me"),

  listMeetings: (q?: string) =>
    request<{ meetings: MeetingPublic[] }>(`/meetings${q ? `?q=${encodeURIComponent(q)}` : ""}`),
  getMeeting: (id: string) => request<MeetingDetail>(`/meetings/${id}`),
  getStatus: (id: string) =>
    request<{ meeting_id: string; status: MeetingDetail["status"]; error: string | null }>(
      `/meetings/${id}/status`,
    ),
  uploadMeeting: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<{ meeting_id: string; status: MeetingDetail["status"] }>("/meetings", {
      method: "POST",
      body: fd,
    });
  },
  updateSummary: (id: string, summary: StructuredSummary) =>
    request<MeetingDetail>(`/meetings/${id}/summary`, {
      method: "PUT",
      body: JSON.stringify({ summary }),
    }),
  retry: (id: string) =>
    request<{ meeting_id: string; status: MeetingDetail["status"] }>(
      `/meetings/${id}/retry`,
      { method: "POST" },
    ),
  remove: (id: string) =>
    request<void>(`/meetings/${id}`, { method: "DELETE" }),
  exportMarkdown: (id: string) => request<string>(`/meetings/${id}/export.md`, {}, "text"),
  exportTranscript: (id: string) =>
    request<string>(`/meetings/${id}/transcript.txt`, {}, "text"),
};
