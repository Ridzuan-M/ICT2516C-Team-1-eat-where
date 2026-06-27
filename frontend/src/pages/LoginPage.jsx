// Login / Register (Report 1 §1.2; FR-AM01, FR-AM05).
// One page, two modes. Client-side validation (SR-04, UX only — the server
// re-validates). Auth is a cookie session via useAuth(); we never touch a token
// (SR-02). Errors are generic — no raw server messages (SR-09).
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";
import * as validate from "../lib/validation.js";

export default function LoginPage() {
  const { login, register } = useAuth();
  const navigate = useNavigate();

  const [mode, setMode] = useState("login"); // "login" | "register"
  const [form, setForm] = useState({ name: "", email: "", password: "", role: "reviewer" });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const update = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }));

  function validateForm() {
    const next = {};
    const emailErr = validate.email(form.email);
    if (emailErr) next.email = emailErr;
    const pwErr = validate.password(form.password);
    if (pwErr) next.password = pwErr;
    if (mode === "register") {
      const nameErr = validate.required(form.name, "Name");
      if (nameErr) next.name = nameErr;
    }
    setErrors(next);
    return Object.keys(next).length === 0;
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setServerError("");
    if (!validateForm()) return;
    setSubmitting(true);
    try {
      if (mode === "login") {
        await login(form.email, form.password);
      } else {
        await register({
          name: form.name,
          email: form.email,
          password: form.password,
          role: form.role,
        });
      }
      navigate("/profile");
    } catch {
      setServerError(
        mode === "login"
          ? "Invalid email or password."
          : "Could not create your account. Try a different email.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  function switchMode() {
    setMode((m) => (m === "login" ? "register" : "login"));
    setErrors({});
    setServerError("");
  }

  return (
    <section style={{ maxWidth: 360 }}>
      <h2>{mode === "login" ? "Log in" : "Create account"}</h2>

      <form onSubmit={handleSubmit} noValidate>
        {mode === "register" && (
          <Field label="Name" id="name" value={form.name} onChange={update("name")} error={errors.name} />
        )}
        <Field label="Email" id="email" type="email" value={form.email} onChange={update("email")} error={errors.email} />
        <Field label="Password" id="password" type="password" value={form.password} onChange={update("password")} error={errors.password} />

        {mode === "register" && (
          <div style={{ marginBottom: "0.75rem" }}>
            <label htmlFor="role">Role</label>
            <br />
            <select id="role" value={form.role} onChange={update("role")}>
              <option value="reviewer">Reviewer</option>
              <option value="merchant">Merchant</option>
            </select>
          </div>
        )}

        {serverError && (
          <p role="alert" style={{ color: "crimson" }}>
            {serverError}
          </p>
        )}

        <button type="submit" disabled={submitting}>
          {submitting ? "Please wait…" : mode === "login" ? "Log in" : "Create account"}
        </button>
      </form>

      <p style={{ marginTop: "1rem" }}>
        {mode === "login" ? "No account? " : "Have an account? "}
        <button type="button" onClick={switchMode} style={{ background: "none", border: 0, color: "#4A6FA5", cursor: "pointer", padding: 0 }}>
          {mode === "login" ? "Create one" : "Log in"}
        </button>
      </p>
    </section>
  );
}

function Field({ label, id, type = "text", value, onChange, error }) {
  return (
    <div style={{ marginBottom: "0.75rem" }}>
      <label htmlFor={id}>{label}</label>
      <br />
      <input id={id} type={type} value={value} onChange={onChange} aria-invalid={!!error} />
      {error && <p style={{ color: "crimson", margin: "0.25rem 0 0" }}>{error}</p>}
    </div>
  );
}
