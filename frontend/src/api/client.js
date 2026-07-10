// Real API client — the ONLY place that talks to the backend.
// Same-origin: Nginx serves the app and proxies /api -> FastAPI, so we call
// relative paths. Auth is a JWT in an HttpOnly cookie (SR-02), so we never read
// or store a token — `credentials: "include"` lets the browser send the cookie.

const BASE = import.meta.env.VITE_API_BASE || "/api";

export class ApiError extends Error {
  constructor(status, message = "Request failed", retryAfter = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.retryAfter = retryAfter; // seconds, from Retry-After (429s)
  }
}

// CSRF seam: reads a non-HttpOnly csrf cookie (double-submit pattern) and
// returns it so we can echo it back as a header on state-changing requests.
// No-op until the backend issues the cookie — the seam is ready (§9.2 CSRF).
function csrfToken() {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : null;
}

async function request(path, { method = "GET", body, headers } = {}) {
  const isWrite = method !== "GET";
  const token = csrfToken();

  const res = await fetch(`${BASE}${path}`, {
    method,
    credentials: "include", // send the HttpOnly session cookie (SR-02)
    headers: {
      "Content-Type": "application/json",
      ...(isWrite && token ? { "X-CSRF-Token": token } : {}),
      ...headers,
    },
    ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
  });

  if (!res.ok) {
    // Session expired / not authenticated: signal the app to drop auth state.
    // AuthContext listens and clears the user, so guards redirect to /login.
    if (res.status === 401) {
      window.dispatchEvent(new Event("auth:unauthorized"));
    }
    // Central, generic error handling — never surface raw server errors (SR-09).
    const retryHeader = res.headers.get("Retry-After");
    const retryAfter = retryHeader ? parseInt(retryHeader, 10) : null;
    throw new ApiError(res.status, "Request failed", retryAfter);
  }
  return res.status === 204 ? null : res.json();
}

export const realApi = {
  get: (path) => request(path),
  post: (path, body) => request(path, { method: "POST", body }),
  put: (path, body) => request(path, { method: "PUT", body }),
  del: (path) => request(path, { method: "DELETE" }),
};
