let access: string | null = null;
const KEY = "es_refresh";
let refreshing: Promise<boolean> | null = null;

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export const hasSession = () => Boolean(access || localStorage.getItem(KEY));
export const token = () => access;

function store(data: { access_token: string; refresh_token: string }) {
  access = data.access_token;
  localStorage.setItem(KEY, data.refresh_token);
}

export function logout() {
  access = null;
  localStorage.removeItem(KEY);
}

/** Rotating refresh tokens are single-use, so tabs must take turns. */
export async function refresh(): Promise<boolean> {
  refreshing ??= (async () => (navigator.locks ? await navigator.locks.request(KEY, rotate) : await rotate()))()
    .finally(() => { refreshing = null; });
  return refreshing;
}

async function rotate(): Promise<boolean> {
  const value = localStorage.getItem(KEY);
  if (!value) return false;
  return fetch("/api/v1/auth/refresh", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: value }),
    keepalive: true,
  })
    .then(async (r) => {
      if (!r.ok) {
        logout();
        return false;
      }
      store(await r.json());
      return true;
    });
}

export async function api<T = any>(path: string, options: { method?: string; body?: unknown } = {}, retry = true): Promise<T> {
  const headers: Record<string, string> = {};
  if (options.body !== undefined) headers["Content-Type"] = "application/json";
  if (access) headers.Authorization = `Bearer ${access}`;
  const response = await fetch(`/api/v1${path}`, {
    method: options.method ?? "GET",
    headers,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  });
  if (response.status === 401 && retry && !path.startsWith("/auth/") && (await refresh())) {
    return api(path, options, false);
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    const details = data?.error?.details?.map((d: any) => `${d.field}: ${d.message}`).join("; ");
    throw new ApiError(response.status, details || data?.error?.message || response.statusText);
  }
  return response.status === 204 ? (undefined as T) : response.json();
}

export async function login(email: string, password: string) {
  store(await api("/auth/login", { method: "POST", body: { email, password } }));
}
