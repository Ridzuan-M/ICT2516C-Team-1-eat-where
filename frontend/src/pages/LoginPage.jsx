// Login / Register (Report 1 §1.2; FR-AM01, FR-AM05).
// One page, two modes. Client-side validation (SR-04, UX only — the server
// re-validates). Auth is a cookie session via useAuth(); we never touch a token
// (SR-02). Errors are generic — no raw server messages (SR-09).
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";
import FormField from "../components/FormField.jsx";
import ErrorMessage from "../components/ErrorMessage.jsx";
import * as validate from "../lib/validation.js";
import styles from "./LoginPage.module.css";


function entropyStrength(pwd) {
  if (!pwd) return null;
  const charset =
    (/[a-z]/.test(pwd) ? 26 : 0) +
    (/[A-Z]/.test(pwd) ? 26 : 0) +
    (/[0-9]/.test(pwd) ? 10 : 0) +
    (/[^a-zA-Z0-9]/.test(pwd) ? 32 : 0);
  const bits = pwd.length * Math.log2(charset || 1);
  if (bits < 40) {
    return { label: "Weak", color: "#e53e3e", width: "25%" };
  }
  if (bits < 60) {
    return { label: "Fair", color: "#dd6b20", width: "50%" };
  }
  if (bits < 80) {
    return { label: "Strong", color: "#38a169", width: "75%" };
  }

  return { label: "Very strong", color: "#2f855a", width: "100%" };
}

export default function LoginPage() {
  const { login, register } = useAuth();
  const navigate = useNavigate();

  const [mode, setMode] = useState("login"); // "login" | "register"
  const [form, setForm] = useState({ name: "", email: "", password: "", role: "reviewer" });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const update = (field) => (e) => {
    const value = e.target.value;
    setForm((f) => ({ ...f, [field]: value }));
    setErrors((prev) => {
      const next = { ...prev };
      delete next[field];
      return next;
    });
    setServerError("");
  };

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

    const sanitizedEmail = String(form.email || "")
      .replace(/[\u200B-\u200D\u2060\uFEFF]/g, "")
      .trim()
      .toLowerCase();

    setSubmitting(true);
    try {
      if (mode === "login") {
        await login(sanitizedEmail, form.password);
        navigate("/profile");
      } else {
        await register({
          name: form.name.trim(),
          email: sanitizedEmail,
          password: form.password,
          role: form.role,
        });
        // New accounts require admin approval — don't log in or redirect.
        setSuccessMsg(
          "Account created! An administrator must approve your account " +
          "before you can log in. You will be notified once approved.",
        );
        setForm((f) => ({ ...f, name: "", email: "", password: "" }));
        setErrors({});
      }
    } catch (err) {
      if (mode === "register" && err?.status === 409) {
        setErrors((prev) => ({
          ...prev,
          email: "An account with this email already exists.",
        }));
        setForm((f) => ({ ...f, password: "" }));
        return;
      }
      if (err?.status === 429) {
        const secs = err.retryAfter;
        const wait =
          secs && secs > 60
            ? `about ${Math.ceil(secs / 60)} minute(s)`
            : secs
              ? `about ${secs} second(s)`
              : "a while";
        setServerError(
          `Too many failed attempts. Please wait ${wait} before trying again.`,
        );
        setForm((f) => ({ ...f, password: "" }));
        return;
      }
      setServerError(
        mode === "login"
          ? "Invalid email or password."
          : "Could not create your account. Password must not be common and be at least 16 characters.",
      );
      setForm((f) => ({ ...f, password: "" }));
    } finally {
      setSubmitting(false);
    }
  }

  function switchMode() {
    setMode((m) => (m === "login" ? "register" : "login"));
    setForm((f) => ({ ...f, password: "" }));
    setErrors({});
    setServerError("");
    setSuccessMsg("");
  }

  return (
    <section className={styles.wrap}>
      <div className={styles.card}>
        <h2 className={styles.heading}>{mode === "login" ? "Log in" : "Create account"}</h2>

        <form onSubmit={handleSubmit} noValidate>
        {mode === "register" && (
          <FormField label="Name" id="name" value={form.name} onChange={update("name")} error={errors.name} />
        )}
        <FormField label="Email" id="email" type="email" value={form.email} onChange={update("email")} error={errors.email} />
        <FormField label="Password" id="password" type="password" value={form.password} onChange={update("password")} error={errors.password} />

        {mode === "register" && (() => {
          const s = entropyStrength(form.password);
          return s ? (
            <div className={styles.strengthMeter}>
              <div className={styles.strengthBar} style={{ width: s.width, background: s.color }} />
              <span className={styles.strengthLabel} style={{ color: s.color }}>{s.label}</span>
            </div>
          ) : null;
        })()}

        {mode === "register" && (
          <div className={styles.field}>
            <label htmlFor="role" className={styles.label}>
              Role
            </label>
            <select id="role" className={styles.select} value={form.role} onChange={update("role")}>
              <option value="reviewer">Reviewer</option>
              <option value="merchant">Merchant</option>
            </select>
          </div>
        )}

        <ErrorMessage
          id="login-server-error"
          message={serverError}
        />

        {successMsg && (
          <p className={styles.success}>
            {successMsg}
          </p>
        )}

          <button type="submit" className={`btn-primary ${styles.submit}`} disabled={submitting}>
            {submitting ? "Please wait…" : mode === "login" ? "Log in" : "Create account"}
          </button>
        </form>

        <p className={styles.switch}>
          {mode === "login" ? "No account? " : "Have an account? "}
          <button type="button" onClick={switchMode} className={styles.linkBtn}>
            {mode === "login" ? "Create one" : "Log in"}
          </button>
        </p>
      </div>
    </section>
  );
}
