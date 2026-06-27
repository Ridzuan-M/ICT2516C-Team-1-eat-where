// Admin / Moderation (Report 1 §1.2; FR-AM04, FR-RV01). Admin-only — the route
// is role-gated and the server enforces authorization (SR-06). Privileged
// actions are recorded server-side in the audit log (SR-11). Review text is
// rendered via JSX (auto-escaped) — XSS-safe (SR-09).
import { useEffect, useState } from "react";
import { api } from "../api";

const cell = { borderBottom: "1px solid #eee", padding: "0.4rem 0.6rem", textAlign: "left" };

export default function AdminPage() {
  const [reviews, setReviews] = useState([]);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([api.get("/reviews"), api.get("/admin/users")])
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

  if (loading) return <p>Loading…</p>;
  if (error)
    return (
      <p role="alert" style={{ color: "crimson" }}>
        {error}
      </p>
    );

  return (
    <section>
      <h2>Admin / Moderation</h2>
      <p style={{ color: "#555" }}>Privileged actions are recorded in the audit log (SR-11).</p>

      <h3>Reviews</h3>
      {reviews.length === 0 ? (
        <p>No reviews.</p>
      ) : (
        <table style={{ borderCollapse: "collapse", width: "100%" }}>
          <thead>
            <tr>
              <th style={cell}>Rating</th>
              <th style={cell}>Text</th>
              <th style={cell} />
            </tr>
          </thead>
          <tbody>
            {reviews.map((r) => (
              <tr key={r.review_id}>
                <td style={cell}>{r.rating}</td>
                <td style={cell}>{r.review_text}</td>
                <td style={cell}>
                  <button type="button" onClick={() => removeReview(r.review_id)}>
                    Remove
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <h3 style={{ marginTop: "1.5rem" }}>Users</h3>
      <table style={{ borderCollapse: "collapse", width: "100%" }}>
        <thead>
          <tr>
            <th style={cell}>Name</th>
            <th style={cell}>Email</th>
            <th style={cell}>Role</th>
            <th style={cell}>Status</th>
            <th style={cell} />
          </tr>
        </thead>
        <tbody>
          {users.map((u) => (
            <tr key={u.user_id}>
              <td style={cell}>{u.name}</td>
              <td style={cell}>{u.email}</td>
              <td style={cell}>
                <select
                  aria-label={`Role for ${u.name}`}
                  value={u.role}
                  onChange={(e) => setUserField(u.user_id, { role: e.target.value })}
                >
                  <option value="reviewer">reviewer</option>
                  <option value="merchant">merchant</option>
                  <option value="administrator">administrator</option>
                </select>
              </td>
              <td style={cell}>{u.status}</td>
              <td style={cell}>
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
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
