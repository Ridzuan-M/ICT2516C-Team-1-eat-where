// Homepage (Report 1 §1.2) — hero + top-rated eateries.
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import RestaurantCard from "../components/RestaurantCard.jsx";
import styles from "./HomePage.module.css";

export default function HomePage() {
  const [top, setTop] = useState([]);

  useEffect(() => {
    let active = true;
    api
      .get("/restaurants")
      .then((data) => {
        if (!active) return;
        const sorted = [...data]
          .sort((a, b) => (b.rating || 0) - (a.rating || 0))
          .slice(0, 3);
        setTop(sorted);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  return (
    <section>
      <div className={styles.hero}>
        <h1 className={styles.title}>Find your next great meal</h1>
        <p className={styles.subtitle}>
          Real reviews from the community — discover where to eat.
        </p>
        <Link to="/reviews" className={styles.cta}>
          Browse reviews
        </Link>
      </div>

      <h2 className={styles.section}>Top rated</h2>
      {top.length === 0 ? (
        <p className={styles.note}>Loading top eateries…</p>
      ) : (
        top.map((r) => <RestaurantCard key={r.restaurant_id} restaurant={r} />)
      )}
    </section>
  );
}
