import type {
  CategoryOut,
  CompetitionCardOut,
  CompetitionDetailOut,
  CompetitionSourcesBundleOut,
  DistrictOut,
  EligibilityCheckIn,
  EligibilityCheckOut,
  OrganisationDetailOut,
  OrganisationSummaryOut,
  PaginatedCompetitionsOut,
  ProvinceOut,
  SearchSuggestOut,
  StatsOut,
  UserMeOut,
} from "@competex/api-client";

const PUBLIC_API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
const INTERNAL_API_BASE = process.env.API_INTERNAL_URL || PUBLIC_API_BASE;

export function getApiBase(): string {
  return typeof window === "undefined" ? INTERNAL_API_BASE : PUBLIC_API_BASE;
}

function getCsrfCookie(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(/(?:^|;\s*)competex_csrf=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : null;
}

export class ApiError extends Error {
  status: number;
  code: string;
  details: Record<string, unknown>;

  constructor(status: number, code: string, message: string, details: Record<string, unknown> = {}) {
    super(message);
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const url = `${getApiBase()}${path}`;
  const headers = new Headers(init.headers);
  if (!(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const csrf = getCsrfCookie();
  if (csrf && init.method && ["POST", "PUT", "PATCH", "DELETE"].includes(init.method.toUpperCase())) {
    headers.set("X-CSRF-Token", csrf);
  }

  const res = await fetch(url, {
    ...init,
    headers,
    credentials: "include",
    cache: typeof window === "undefined" ? "no-store" : init.cache,
  });

  if (!res.ok) {
    let body: { code?: string; message?: string; details?: Record<string, unknown> } = {};
    try {
      body = await res.json();
    } catch {
      body = { code: `HTTP_${res.status}`, message: res.statusText || "Request failed" };
    }
    throw new ApiError(res.status, body.code || `HTTP_${res.status}`, body.message || "Request failed", body.details);
  }
  return (await res.json()) as T;
}

export const api = {
  stats: () => apiFetch<StatsOut>("/stats"),
  competitions: (params?: URLSearchParams | Record<string, string | undefined>) => {
    const sp = params instanceof URLSearchParams ? params : new URLSearchParams();
    if (params && !(params instanceof URLSearchParams)) {
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== "") sp.set(k, v);
      });
    }
    const qs = sp.toString();
    return apiFetch<PaginatedCompetitionsOut>(`/competitions${qs ? `?${qs}` : ""}`);
  },
  featured: () => apiFetch<CompetitionCardOut[]>("/competitions/featured"),
  closingSoon: () => apiFetch<CompetitionCardOut[]>("/competitions/closing-soon"),
  recent: () => apiFetch<CompetitionCardOut[]>("/competitions/recent"),
  detail: (slug: string) => apiFetch<CompetitionDetailOut>(`/competitions/${encodeURIComponent(slug)}`),
  sources: (slug: string) => apiFetch<CompetitionSourcesBundleOut>(`/competitions/${encodeURIComponent(slug)}/sources`),
  categories: () => apiFetch<CategoryOut[]>("/categories"),
  organisations: () => apiFetch<OrganisationSummaryOut[]>("/organisations"),
  organisation: (slugOrId: string) => apiFetch<OrganisationDetailOut>(`/organisations/${encodeURIComponent(slugOrId)}`),
  provinces: () => apiFetch<ProvinceOut[]>("/geo/provinces"),
  districts: () => apiFetch<DistrictOut[]>("/geo/districts"),
  suggest: (q: string) => apiFetch<SearchSuggestOut>(`/search/suggest?q=${encodeURIComponent(q)}`),
  checkEligibility: (payload: EligibilityCheckIn) =>
    apiFetch<EligibilityCheckOut>("/eligibility/check", { method: "POST", body: JSON.stringify(payload) }),
  subscribeNewsletter: (email: string, preferred_categories: string[] = []) =>
    apiFetch<{ subscribed: boolean; email: string }>("/newsletter/subscribe", {
      method: "POST",
      body: JSON.stringify({ email, preferred_categories }),
    }),
  me: () => apiFetch<UserMeOut>("/users/me"),
  login: (email: string, password: string) =>
    apiFetch<UserMeOut>("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  register: (email: string, password: string, full_name: string, role = "user") =>
    apiFetch<UserMeOut>("/auth/register", { method: "POST", body: JSON.stringify({ email, password, full_name, role }) }),
  logout: () => apiFetch<{ logged_out: boolean }>("/auth/logout", { method: "POST" }),
  saveCompetition: (competition_id: string) =>
    apiFetch<{ saved: boolean }>("/users/me/saved", { method: "POST", body: JSON.stringify({ competition_id }) }),
  unsaveCompetition: (competition_id: string) =>
    apiFetch<{ removed: boolean }>(`/users/me/saved/${encodeURIComponent(competition_id)}`, { method: "DELETE" }),
  trackCompetition: (competition_id: string, status: "viewed" | "applied" | "completed") =>
    apiFetch(`/users/me/tracking/${encodeURIComponent(competition_id)}`, {
      method: "POST",
      body: JSON.stringify({ status }),
    }),
};
