// A single review. Text is rendered via JSX (auto-escaped) — XSS-safe (SR-09).
// Edit/Delete shown only for the author's own review (UX — the server enforces
// ownership on the actual request, SR-05).
import RatingStars from "./RatingStars.jsx";

export default function ReviewCard({ review, canManage, onEdit, onDelete }) {
  return (
    <article
      style={{ border: "1px solid #eee", borderRadius: 8, padding: "1rem", marginBottom: "0.75rem" }}
    >
      <RatingStars value={review.rating} />
      <p style={{ margin: "0.5rem 0" }}>{review.review_text}</p>
      {canManage && (
        <div style={{ display: "flex", gap: "0.5rem" }}>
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
