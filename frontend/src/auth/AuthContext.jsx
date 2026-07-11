// Shared auth state: "who is logged in?" available app-wide via useAuth().
// On load it asks the backend (/profile, via the session cookie); a 401 means
// not logged in. login/register/logout go through the same API client.
import { createContext, useContext, useEffect, useState } from "react";
import { api, ApiError } from "../api";

export const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get("/profile")
      .then(setUser)
      .catch((err) => {
        // 401 = simply not logged in; anything else we still treat as logged out.
        if (!(err instanceof ApiError) || err.status !== 401) {
          // (could surface a generic "couldn't reach server" notice here)
        }
        setUser(null);
      })
      .finally(() => setLoading(false));

    // If any request later returns 401 (session expired), drop auth state —
    // route guards then send the user to /login.
    const onUnauthorized = () => setUser(null);
    window.addEventListener("auth:unauthorized", onUnauthorized);
    return () => window.removeEventListener("auth:unauthorized", onUnauthorized);
  }, []);

  async function login(email, password) {
    const u = await api.post("/auth/login", { email, password });
    setUser(u);
    return u;
  }

  async function register(payload) {
    const result = await api.post("/auth/register", payload);
    // New accounts are created as "pending" and require admin approval.
    // The backend returns a message, NOT a user object, and NO JWT cookie
    // is set — so we must NOT call setUser() here.  Return the result so
    // the caller can show the pending-approval notification.
    return result;
  }

  async function logout() {
    await api.post("/auth/logout");
    setUser(null);
  }

  // updateUser(u) reflects a profile edit; updateUser(null) clears on deletion.
  const value = { user, loading, login, register, logout, updateUser: setUser };
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within <AuthProvider>");
  return ctx;
}
