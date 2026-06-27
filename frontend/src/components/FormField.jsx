// Labelled input with an inline validation error. Reused across forms.
import styles from "./FormField.module.css";

export default function FormField({ label, id, type = "text", value, onChange, error }) {
  return (
    <div className={styles.field}>
      <label htmlFor={id} className={styles.label}>
        {label}
      </label>
      <input
        id={id}
        type={type}
        className={styles.input}
        value={value}
        onChange={onChange}
        aria-invalid={!!error}
      />
      {error && <p className={styles.error}>{error}</p>}
    </div>
  );
}
