// Write or edit a review (FR-RV01). Validates rating (1–5) and text (SR-04, UX);
// the server re-validates. Calls onSubmit({ rating, review_text }) when valid.
import { useState } from "react";
import RatingStars from "./RatingStars.jsx";
import * as validate from "../lib/validation.js";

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
      <div style={{ marginBottom: "0.5rem" }}>
        <span>Rating</span>
        <RatingStars value={rating} onChange={setRating} />
        {errors.rating && <p style={{ color: "crimson", margin: "0.25rem 0 0" }}>{errors.rating}</p>}
      </div>

      <div style={{ marginBottom: "0.5rem" }}>
        <label htmlFor="review_text">Review</label>
        <br />
        <textarea
          id="review_text"
          rows={3}
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        {errors.text && <p style={{ color: "crimson", margin: "0.25rem 0 0" }}>{errors.text}</p>}
      </div>

      <button type="submit" disabled={submitting}>
        {submitting ? "Saving…" : submitLabel}
      </button>
    </form>
  );
}
