// Admin / Moderation (Report 1 §1.2; FR-AM04, FR-RV01). Admin-only — the route
// is role-gated and the server enforces authorization (SR-06). Privileged
// actions are recorded server-side in the audit log (SR-11). Review text is
// rendered via JSX (auto-escaped) — XSS-safe (SR-09).
import { useEffect, useState } from "react";
import { api } from "../api";
import { useAuth } from "../auth/AuthContext.jsx";
import styles from "./AdminPage.module.css";

export default function AdminPage() {
  const { user: currentUser } = useAuth();
  const [reviews, setReviews] = useState([]);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([api.get("/admin/reviews"), api.get("/admin/users")])
      .then(([rv, us]) => {
        if (active) {
          setReviews(rv);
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

  async function setUserField(userId, patch) {
    await api.put(`/admin/users/${userId}`, patch);
    setUsers((list) => list.map((u) => (u.user_id === userId ? { ...u, ...patch } : u)));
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

      <h3 className={styles.section}>Reviews</h3>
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

      <h3 className={styles.section}>Users</h3>
      <div className={styles.tableWrap}>
      <table className={styles.table}>
        <thead>
          <tr>
            <th className={styles.cell}>Name</th>
            <th className={styles.cell}>Email</th>
            <th className={styles.cell}>Role</th>
            <th className={styles.cell}>Status</th>
            <th className={styles.cell} />
          </tr>
        </thead>
        <tbody>
          {users.map((u) => (
            <tr key={u.user_id}>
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
              <td className={styles.cell}>{u.status}</td>
              <td className={styles.cell}>
                {u.user_id !== currentUser?.user_id && (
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
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>
    </section>
  );
}
