// Profile (Report 1 §1.2; FR-AM02/03/04): view + edit own profile, list authored
// reviews, delete account. The user is identified by the session, never a URL id
// (SR-09). Validation is client-side UX (SR-04); the server re-validates.
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api";
import { useAuth } from "../auth/AuthContext.jsx";
import FormField from "../components/FormField.jsx";
import ReviewCard from "../components/ReviewCard.jsx";
import * as validate from "../lib/validation.js";

export default function ProfilePage() {
  const { user, updateUser } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    name: user?.name ?? "",
    email: user?.email ?? "",
    bio: user?.bio ?? "",
    password: "",
  });
  const [errors, setErrors] = useState({});
  const [status, setStatus] = useState("");
  const [serverError, setServerError] = useState("");
  const [reviews, setReviews] = useState([]);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!user) return;
    let active = true;
    api
      .get(`/reviews?user_id=${user.user_id}`)
      .then((rv) => active && setReviews(rv))
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [user]);

  const update = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }));

  function validateForm() {
    const next = {};
    const nameErr = validate.required(form.name, "Name");
    if (nameErr) next.name = nameErr;
    const emailErr = validate.email(form.email);
    if (emailErr) next.email = emailErr;
    if (form.password) {
      const pwErr = validate.password(form.password);
      if (pwErr) next.password = pwErr;
    }
    setErrors(next);
    return Object.keys(next).length === 0;
  }

  async function handleSave(e) {
    e.preventDefault();
    setStatus("");
    setServerError("");
    if (!validateForm()) return;
    setSaving(true);
    try {
      const payload = { name: form.name, email: form.email, bio: form.bio };
      if (form.password) payload.password = form.password;
      const updated = await api.put("/profile", payload);
      updateUser(updated);
      setForm((f) => ({ ...f, password: "" }));
      setStatus("Profile updated.");
    } catch {
      setServerError("Couldn't save your changes. Please try again.");
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete() {
    if (!window.confirm("Delete your account? This cannot be undone.")) return;
    try {
      await api.del("/profile");
      updateUser(null);
      navigate("/");
    } catch {
      setServerError("Couldn't delete your account. Please try again.");
    }
  }

  if (!user) return null; // protected route — shouldn't render logged-out

  return (
    <section style={{ maxWidth: 480 }}>
      <h2>Profile</h2>

      <form onSubmit={handleSave} noValidate>
        <FormField label="Name" id="name" value={form.name} onChange={update("name")} error={errors.name} />
        <FormField label="Email" id="email" type="email" value={form.email} onChange={update("email")} error={errors.email} />
        <div style={{ marginBottom: "0.75rem" }}>
          <label htmlFor="bio">Bio</label>
          <br />
          <textarea id="bio" rows={3} value={form.bio} onChange={update("bio")} />
        </div>
        <FormField
          label="New password (leave blank to keep)"
          id="password"
          type="password"
          value={form.password}
          onChange={update("password")}
          error={errors.password}
        />

        {status && (
          <p role="status" style={{ color: "green" }}>
            {status}
          </p>
        )}
        {serverError && (
          <p role="alert" style={{ color: "crimson" }}>
            {serverError}
          </p>
        )}

        <button type="submit" disabled={saving}>
          {saving ? "Saving…" : "Save changes"}
        </button>
      </form>

      <h3>Your reviews</h3>
      {reviews.length === 0 ? (
        <p>You haven&apos;t written any reviews yet.</p>
      ) : (
        reviews.map((r) => <ReviewCard key={r.review_id} review={r} />)
      )}

      <h3 style={{ marginTop: "2rem" }}>Danger zone</h3>
      <button type="button" onClick={handleDelete} style={{ color: "crimson" }}>
        Delete account
      </button>
    </section>
  );
}
