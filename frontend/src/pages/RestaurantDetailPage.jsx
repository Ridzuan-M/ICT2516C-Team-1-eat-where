// Restaurant detail (Report 1 §1.2; FR-RV01, FR-RV03): info + map + reviews,
// and write/edit/delete for the logged-in user's own review. Ownership shown in
// the UI is convenience only — the server enforces it (SR-05).
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api";
import { useAuth } from "../auth/AuthContext.jsx";
import RatingStars from "../components/RatingStars.jsx";
import MapView from "../components/MapView.jsx";
import ReviewCard from "../components/ReviewCard.jsx";
import ReviewForm from "../components/ReviewForm.jsx";
import styles from "./RestaurantDetailPage.module.css";

export default function RestaurantDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();

  const [restaurant, setRestaurant] = useState(null);
  const [reviews, setReviews] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    Promise.all([api.get(`/restaurants/${id}`), api.get(`/reviews?restaurant_id=${id}`)])
      .then(([r, rv]) => {
        if (active) {
          setRestaurant(r);
          setReviews(rv);
        }
      })
      .catch(() => active && setError("Couldn't load this restaurant."))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [id]);

  async function createReview(payload) {
    const created = await api.post("/reviews", { ...payload, restaurant_id: Number(id) });
    setReviews((list) => [{ ...created, user_id: user?.user_id }, ...list]);
  }

  async function updateReview(payload) {
    await api.put(`/reviews/${editing.review_id}`, payload);
    setReviews((list) =>
      list.map((r) => (r.review_id === editing.review_id ? { ...r, ...payload } : r)),
    );
    setEditing(null);
  }

  async function deleteReview(reviewId) {
    await api.del(`/reviews/${reviewId}`);
    setReviews((list) => list.filter((r) => r.review_id !== reviewId));
  }

  if (loading) return <p className={styles.note}>Loading…</p>;
  if (error)
    return (
      <p role="alert" style={{ color: "var(--danger)" }}>
        {error}
      </p>
    );
  if (!restaurant) return null;

  return (
    <section>
      <h2 className={styles.heading}>{restaurant.restaurant_name}</h2>
      <p className={styles.meta}>
        {restaurant.cuisine_type} · {restaurant.location}
      </p>
      <div className={styles.ratingRow}>
        <RatingStars value={Math.round(restaurant.avg_rating)} />
        <span className={styles.ratingScore}>
          {restaurant.avg_rating != null ? `${restaurant.avg_rating}/5` : "No ratings yet"}
        </span>
      </div>
      <p className={styles.desc}>{restaurant.description}</p>

      <MapView
        lat={restaurant.latitude}
        lng={restaurant.longitude}
        name={restaurant.restaurant_name}
      />

      <h3 className={styles.section}>Reviews</h3>
      {reviews.length === 0 && <p className={styles.note}>No reviews yet.</p>}
      {reviews.map((r) =>
        editing?.review_id === r.review_id ? (
          <ReviewForm key={r.review_id} initial={r} onSubmit={updateReview} submitLabel="Save changes" />
        ) : (
          <ReviewCard
            key={r.review_id}
            review={r}
            canManage={!!user && user.user_id === r.user_id}
            onEdit={() => setEditing(r)}
            onDelete={() => deleteReview(r.review_id)}
          />
        ),
      )}

      {user ? (
        <>
          <h3 className={styles.section}>Write a review</h3>
          <ReviewForm onSubmit={createReview} />
        </>
      ) : (
        <p className={styles.note}><Link to="/login">Log in</Link> to write a review.</p>
      )}
    </section>
  );
}
