// Write or edit a review (FR-RV01). Validates rating (1–5) and text (SR-04, UX);
// the server re-validates. Calls onSubmit({ rating, review_text }) when valid.
import { useState } from "react";
import RatingStars from "./RatingStars.jsx";
import * as validate from "../lib/validation.js";
import styles from "./ReviewForm.module.css";

export default function ReviewForm({ initial, onSubmit, submitLabel = "Post review" }) {
  const [rating, setRating] = useState(initial?.rating ?? 0);
  const [text, setText] = useState(initial?.review_text ?? "");
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    const next = {};
    const ratingErr = validate.rating(rating);
    if (ratingErr) next.rating = ratingErr;
    const textErr = validate.required(text, "Review") || validate.maxLength(text, 1000, "Review");
    if (textErr) next.text = textErr;
    setErrors(next);
    if (Object.keys(next).length) return;

    setSubmitting(true);
    try {
      await onSubmit({ rating, review_text: text });
      if (!initial) {
        setRating(0);
        setText("");
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} noValidate>
      <div className={styles.field}>
        <span className={styles.label}>Rating</span>
        <RatingStars value={rating} onChange={setRating} />
        {errors.rating && <p className={styles.error}>{errors.rating}</p>}
      </div>

      <div className={styles.field}>
        <label htmlFor="review_text" className={styles.label}>
          Review
        </label>
        <textarea
          id="review_text"
          className={styles.textarea}
          rows={3}
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        {errors.text && <p className={styles.error}>{errors.text}</p>}
      </div>

      <button type="submit" className="btn-primary" disabled={submitting}>
        {submitting ? "Saving…" : submitLabel}
      </button>
    </form>
  );
}
