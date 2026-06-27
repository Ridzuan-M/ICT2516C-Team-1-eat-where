// Star rating. Display-only by default; interactive when `onChange` is given.
import styles from "./RatingStars.module.css";

export default function RatingStars({ value = 0, onChange, max = 5 }) {
  const interactive = typeof onChange === "function";
  const stars = [];

  for (let i = 1; i <= max; i++) {
    const filled = i <= value;
    const cls = filled ? styles.filled : styles.empty;
    if (interactive) {
      stars.push(
        <button
          key={i}
          type="button"
          aria-label={`Rate ${i} star${i > 1 ? "s" : ""}`}
          onClick={() => onChange(i)}
          className={`${styles.btn} ${cls}`}
        >
          {filled ? "★" : "☆"}
        </button>,
      );
    } else {
      stars.push(
        <span key={i} className={cls} aria-hidden="true">
          {filled ? "★" : "☆"}
        </span>,
      );
    }
  }

  return (
    <span
      role={interactive ? "group" : undefined}
      aria-label={interactive ? "Rating" : `${value} out of ${max} stars`}
      className={`${styles.group} ${interactive ? "" : styles.display}`}
    >
      {stars}
    </span>
  );
}
