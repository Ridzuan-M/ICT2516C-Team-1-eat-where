// One restaurant in the search results. Links to the detail page.
// All fields are rendered via JSX (auto-escaped) — XSS-safe (SR-09).
import { Link } from "react-router-dom";

export default function RestaurantCard({ restaurant }) {
  const { restaurant_id, restaurant_name, cuisine_type, location, rating, description } =
    restaurant;

  return (
    <article
      style={{ border: "1px solid #eee", borderRadius: 8, padding: "1rem", marginBottom: "0.75rem" }}
    >
      <h3 style={{ margin: "0 0 0.25rem" }}>
        <Link to={`/restaurants/${restaurant_id}`}>{restaurant_name}</Link>
      </h3>
      <p style={{ margin: "0 0 0.25rem", color: "#555" }}>
        {cuisine_type} · {location} · ★ {rating}
      </p>
      <p style={{ margin: 0 }}>{description}</p>
    </article>
  );
}
