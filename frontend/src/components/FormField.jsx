// Labelled input with an inline validation error. Reused across forms.
export default function FormField({ label, id, type = "text", value, onChange, error }) {
  return (
    <div style={{ marginBottom: "0.75rem" }}>
      <label htmlFor={id}>{label}</label>
      <br />
      <input id={id} type={type} value={value} onChange={onChange} aria-invalid={!!error} />
      {error && <p style={{ color: "crimson", margin: "0.25rem 0 0" }}>{error}</p>}
    </div>
  );
}
