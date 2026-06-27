// Star rating. Display-only by default; interactive when `onChange` is given.
export default function RatingStars({ value = 0, onChange, max = 5 }) {
  const interactive = typeof onChange === "function";
  const stars = [];

  for (let i = 1; i <= max; i++) {
    const filled = i <= value;
    if (interactive) {
      stars.push(
        <button
          key={i}
          type="button"
          aria-label={`Rate ${i} star${i > 1 ? "s" : ""}`}
          onClick={() => onChange(i)}
          style={{ background: "none", border: 0, cursor: "pointer", fontSize: "1.25rem", padding: 0 }}
        >
          {filled ? "★" : "☆"}
        </button>,
      );
    } else {
      stars.push(
        <span key={i} aria-hidden="true">
          {filled ? "★" : "☆"}
        </span>,
      );
    }
  }

  return (
    <div
      role={interactive ? "group" : undefined}
      aria-label={interactive ? "Rating" : `${value} out of ${max} stars`}
    >
      {stars}
    </div>
  );
}
