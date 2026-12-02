// Every call to Django goes through apiFetch, so the login cookies are always sent.
//
// In production the address is empty: vercel.json forwards /api to Render, so the
// browser sees one site and treats the HttpOnly cookies as first-party. Pointing
// the deployed site straight at Render would make them third-party cookies, which
// browsers block. In dev it uses VITE_API_URL, or local Django.
const API_BASE = import.meta.env.PROD
  ? ""
  : (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/+$/, "");

async function send(path, options) {
  return fetch(`${API_BASE}${path}`, {
    credentials: "include",
    ...options,
    headers: { "Content-Type": "application/json", ...options?.headers },
  });
}

// One refresh at a time: the old refresh token stops working as soon as it's used,
// so requests that expire together must share a single refresh.
let refreshing = null;
function refreshSession() {
  if (!refreshing) {
    refreshing = send("/api/auth/refresh/", { method: "POST" })
      .then((response) => response.ok)
      .catch(() => false)
      .finally(() => {
        refreshing = null;
      });
  }
  return refreshing;
}

// The access token lasts 5 minutes. When it expires, renew it and retry once.
export async function apiFetch(path, options) {
  const response = await send(path, options);
  if (response.status !== 401 || path === "/api/auth/refresh/") return response;
  return (await refreshSession()) ? send(path, options) : response;
}

// Calls that can't fail because of an expired session: no refresh, no retry.
export const publicFetch = send;

export function postBody(body) {
  return { method: "POST", body: JSON.stringify(body) };
}

// Our errors use "error"; Django REST Framework's own (like rate limits) use "detail".
export async function errorMessage(response, fallback) {
  const data = await response.json().catch(() => ({}));
  return data.error || data.detail || fallback;
}
