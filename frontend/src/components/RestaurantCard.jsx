// One restaurant in the search results. Links to the detail page.
// All fields are rendered via JSX (auto-escaped) — XSS-safe (SR-09).
import { Link } from "react-router-dom";
import RatingStars from "./RatingStars.jsx";
import styles from "./RestaurantCard.module.css";

export default function RestaurantCard({ restaurant }) {
  const { restaurant_id, restaurant_name, cuisine_type, location, avg_rating, description } =
    restaurant;

  return (
    <Link to={`/restaurants/${restaurant_id}`} className={styles.card}>
      <div className={styles.head}>
        <div>
          <h3 className={styles.name}>{restaurant_name}</h3>
          <p className={styles.meta}>
            {cuisine_type} · {location}
          </p>
        </div>
        <div className={styles.ratingWrap}>
          <RatingStars value={Math.round(avg_rating)} />
          <p className={styles.score}>{avg_rating != null ? `${avg_rating}/5` : "—"}</p>
        </div>
      </div>
      <p className={styles.desc}>{description}</p>
    </Link>
  );
}
