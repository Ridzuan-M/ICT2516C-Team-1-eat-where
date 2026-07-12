// Admin / Moderation (Report 1 §1.2; FR-AM04, FR-RV01). Admin-only — the route
// is role-gated and the server enforces authorization (SR-06). Privileged
// actions are recorded server-side in the audit log (SR-11). All rendered
// content goes through JSX (auto-escaped) — XSS-safe (SR-09).
import { useEffect, useState } from "react";
import { api } from "../api";
import { useAuth } from "../auth/AuthContext.jsx";
import styles from "./AdminPage.module.css";

const TABS = [
  { id: "reviews", label: "Reviews" },
  { id: "restaurants", label: "Restaurants" },
  { id: "users", label: "Users" },
];

export default function AdminPage() {
  const { user: currentUser } = useAuth();
  const [tab, setTab] = useState("reviews");
  const [reviews, setReviews] = useState([]);
  const [restaurants, setRestaurants] = useState([]);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([
      api.get("/admin/reviews"),
      api.get("/admin/restaurants"),
      api.get("/admin/users"),
    ])
      .then(([rv, rs, us]) => {
        if (active) {
          setReviews(rv);
          setRestaurants(rs);
          setUsers(us);
        }
      })
      .catch(() => active && setError("Couldn't load admin data."))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  async function removeReview(reviewId) {
    await api.del(`/reviews/${reviewId}`);
    setReviews((list) => list.filter((r) => r.review_id !== reviewId));
  }

  async function setRestaurantStatus(id, status) {
    await api.put(`/restaurants/${id}`, { status });
    setRestaurants((list) =>
      list.map((r) => (r.restaurant_id === id ? { ...r, status } : r)),
    );
  }

  async function setUserField(userId, patch) {
    await api.put(`/admin/users/${userId}`, patch);
    setUsers((list) => list.map((u) => (u.user_id === userId ? { ...u, ...patch } : u)));
  }

  async function approveUser(userId) {
    await api.post(`/admin/users/${userId}/approve`);
    setUsers((list) =>
      list.map((u) => (u.user_id === userId ? { ...u, status: "active" } : u)),
    );
  }

  /** Extract a short browser/OS summary from a User-Agent string. */
  function uaSummary(ua) {
    if (!ua) return "—";
    const m = ua.match(/\(([^)]+)\)/);
    const os = m ? m[1].split(";")[0]?.trim() : "";
    const browser = ua.includes("Firefox/")
      ? "Firefox"
      : ua.includes("Chrome/")
        ? "Chrome"
        : ua.includes("Safari/")
          ? "Safari"
          : "";
    return browser ? `${browser} / ${os}` : os || ua.slice(0, 40);
  }

  function fmtDate(iso) {
    if (!iso) return "—";
    const d = new Date(iso);
    return d.toLocaleString(undefined, { dateStyle: "short", timeStyle: "short" });
  }

  if (loading) return <p className={styles.note}>Loading…</p>;
  if (error)
    return (
      <p role="alert" style={{ color: "var(--danger)" }}>
        {error}
      </p>
    );

  return (
    <section>
      <h2 className={styles.heading}>Admin / Moderation</h2>
      <p className={styles.note}>Privileged actions are recorded in the audit log (SR-11).</p>

      <div className={styles.tabs} role="tablist" aria-label="Admin functions">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            aria-selected={tab === t.id}
            className={`${styles.tab} ${tab === t.id ? styles.tabActive : ""}`}
            onClick={() => setTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "reviews" && (
        <div className={styles.tabPanel} role="tabpanel">
          {reviews.length === 0 ? (
            <p className={styles.note}>No reviews.</p>
          ) : (
            <div className={styles.tableWrap}>
              <table className={styles.table}>
                <thead>
                  <tr>
                    <th className={styles.cell}>Reviewer</th>
                    <th className={styles.cell}>Restaurant</th>
                    <th className={styles.cell}>Rating</th>
                    <th className={styles.cell}>Text</th>
                    <th className={styles.cell} />
                  </tr>
                </thead>
                <tbody>
                  {reviews.map((r) => (
                    <tr key={r.review_id}>
                      <td className={styles.cell}>{r.reviewer_name ?? "—"}</td>
                      <td className={styles.cell}>{r.restaurant_name ?? "—"}</td>
                      <td className={styles.cell}>{r.rating}</td>
                      <td className={styles.cell}>{r.review_text}</td>
                      <td className={styles.cell}>
                        <button type="button" onClick={() => removeReview(r.review_id)}>
                          Remove
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {tab === "restaurants" && (
        <div className={styles.tabPanel} role="tabpanel">
          {restaurants.length === 0 ? (
            <p className={styles.note}>No restaurants.</p>
          ) : (
            <div className={styles.tableWrap}>
              <table className={styles.table}>
                <thead>
                  <tr>
                    <th className={styles.cell}>Name</th>
                    <th className={styles.cell}>Cuisine</th>
                    <th className={styles.cell}>Location</th>
                    <th className={styles.cell}>Status</th>
                    <th className={styles.cell} />
                  </tr>
                </thead>
                <tbody>
                  {restaurants.map((r) => (
                    <tr
                      key={r.restaurant_id}
                      className={r.status === "hidden" ? styles.pendingRow : ""}
                    >
                      <td className={styles.cell}>{r.restaurant_name}</td>
                      <td className={styles.cell}>{r.cuisine_type ?? "—"}</td>
                      <td className={styles.cell}>{r.location ?? "—"}</td>
                      <td className={styles.cell}>
                        <span className={styles[`status_${r.status}`] || ""}>{r.status}</span>
                      </td>
                      <td className={styles.cell}>
                        <button
                          type="button"
                          onClick={() =>
                            setRestaurantStatus(
                              r.restaurant_id,
                              r.status === "hidden" ? "active" : "hidden",
                            )
                          }
                        >
                          {r.status === "hidden" ? "Unhide" : "Hide"}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {tab === "users" && (
        <div className={styles.tabPanel} role="tabpanel">
          <div className={styles.tableWrap}>
            <table className={styles.table}>
              <thead>
                <tr>
                  <th className={styles.cell}>Name</th>
                  <th className={styles.cell}>Email</th>
                  <th className={styles.cell}>Role</th>
                  <th className={styles.cell}>Status</th>
                  <th className={styles.cell}>Registered</th>
                  <th className={styles.cell}>IP</th>
                  <th className={styles.cell}>UA</th>
                  <th className={styles.cell} />
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.user_id} className={u.status === "pending" ? styles.pendingRow : ""}>
                    <td className={styles.cell}>{u.name}</td>
                    <td className={styles.cell}>{u.email}</td>
                    <td className={styles.cell}>
                      {u.user_id === currentUser?.user_id ? (
                        <span>{u.role}</span>
                      ) : (
                        <select
                          aria-label={`Role for ${u.name}`}
                          value={u.role}
                          onChange={(e) => setUserField(u.user_id, { role: e.target.value })}
                        >
                          <option value="reviewer">reviewer</option>
                          <option value="merchant">merchant</option>
                          <option value="administrator">administrator</option>
                        </select>
                      )}
                    </td>
                    <td className={styles.cell}>
                      <span className={styles[`status_${u.status}`] || ""}>{u.status}</span>
                    </td>
                    <td className={`${styles.cell} ${styles.dateCell}`}>
                      {fmtDate(u.registered_at || u.created_at)}
                    </td>
                    <td className={`${styles.cell} ${styles.monoCell}`}>
                      {u.registration_ip || "—"}
                    </td>
                    <td className={`${styles.cell} ${styles.uaCell}`} title={u.registration_ua || ""}>
                      {uaSummary(u.registration_ua)}
                    </td>
                    <td className={styles.cell}>
                      {u.user_id !== currentUser?.user_id &&
                        (u.status === "pending" ? (
                          <button
                            type="button"
                            className={styles.approveBtn}
                            onClick={() => approveUser(u.user_id)}
                          >
                            Approve
                          </button>
                        ) : (
                          <button
                            type="button"
                            onClick={() =>
                              setUserField(u.user_id, {
                                status: u.status === "active" ? "deactivated" : "active",
                              })
                            }
                          >
                            {u.status === "active" ? "Deactivate" : "Activate"}
                          </button>
                        ))}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  );
}
