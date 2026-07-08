// A single review. Text is rendered via JSX (auto-escaped) — XSS-safe (SR-09).
// Edit/Delete shown only for the author's own review (UX — the server enforces
// ownership on the actual request, SR-05).
import RatingStars from "./RatingStars.jsx";
import styles from "./ReviewCard.module.css";

export default function ReviewCard({ review, canManage, onEdit, onDelete }) {
  return (
    <article className={styles.card}>
      <div className={styles.ratingRow}>
        <RatingStars value={review.rating} />
        <span className={styles.ratingScore}>{review.rating}/5</span>
      </div>
      <p className={styles.text}>{review.review_text}</p>
      {canManage && (
        <div className={styles.actions}>
          <button type="button" onClick={onEdit}>
            Edit
          </button>
          <button type="button" onClick={onDelete}>
            Delete
          </button>
        </div>
      )}
    </article>
  );
}
