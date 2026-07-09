// Reviews browse + search (Report 1 §1.2; FR-RV02). Fetches restaurants and
// filters them by search query, cuisine, location, and minimum rating.
// (Filtering is client-side here for simplicity; moving search server-side is a
// scale refinement for the real backend — SR-08.)
import { useEffect, useMemo, useState } from "react";
import { api } from "../api";
import SearchBar from "../components/SearchBar.jsx";
import FilterControls from "../components/FilterControls.jsx";
import RestaurantCard from "../components/RestaurantCard.jsx";
import styles from "./ReviewsPage.module.css";

export default function ReviewsPage() {
  const [all, setAll] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [filters, setFilters] = useState({ cuisine: "", location: "", minRating: "0" });

  useEffect(() => {
    let active = true;
    api
      .get("/restaurants")
      .then((data) => active && setAll(data))
      .catch(() => active && setError("Couldn't load restaurants. Please try again."))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  const cuisines = useMemo(
    () => [...new Set(all.map((r) => r.cuisine_type).filter(Boolean))].sort(),
    [all],
  );

  const results = useMemo(() => {
    const q = query.trim().toLowerCase();
    const loc = filters.location.trim().toLowerCase();
    const min = Number(filters.minRating);
    return all.filter(
      (r) =>
        (!q || r.restaurant_name.toLowerCase().includes(q)) &&
        (!filters.cuisine || r.cuisine_type === filters.cuisine) &&
        (!loc || (r.location || "").toLowerCase().includes(loc)) &&
        (!min || (r.avg_rating || 0) >= min),
    );
  }, [all, query, filters]);

  return (
    <section>
      <h2 className={styles.heading}>Reviews</h2>
      <SearchBar value={query} onChange={setQuery} />
      <FilterControls filters={filters} cuisines={cuisines} onChange={setFilters} />

      {loading && <p className={styles.note}>Loading…</p>}
      {error && (
        <p role="alert" style={{ color: "var(--danger)" }}>
          {error}
        </p>
      )}
      {!loading && !error && results.length === 0 && (
        <p className={styles.note}>No restaurants match your search.</p>
      )}

      {results.map((r) => (
        <RestaurantCard key={r.restaurant_id} restaurant={r} />
      ))}
    </section>
  );
}
