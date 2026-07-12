// Displays a reusable, accessible error message.
import styles from "./ErrorMessage.module.css";

export default function ErrorMessage({ message, id }) {
  if (!message) {
    return null;
  }

  return (
    <p
      id={id}
      className={styles.error}
      role="alert"
      aria-live="polite"
    >
      {message}
    </p>
  );
}