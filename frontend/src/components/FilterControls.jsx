// Cuisine / location / rating filters (FR-RV02). Controlled by the parent.
import styles from "./FilterControls.module.css";

export default function FilterControls({ filters, cuisines, onChange }) {
  const set = (key) => (e) => onChange({ ...filters, [key]: e.target.value });

  return (
    <div className={styles.row}>
      <div className={styles.field}>
        <label htmlFor="cuisine" className={styles.label}>
          Cuisine
        </label>
        <select id="cuisine" value={filters.cuisine} onChange={set("cuisine")}>
          <option value="">All</option>
          {cuisines.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
      </div>

      <div className={styles.field}>
        <label htmlFor="location" className={styles.label}>
          Location
        </label>
        <input
          id="location"
          value={filters.location}
          onChange={set("location")}
          placeholder="e.g. Tampines"
        />
      </div>

      <div className={styles.field}>
        <label htmlFor="minRating" className={styles.label}>
          Min rating
        </label>
        <select id="minRating" value={filters.minRating} onChange={set("minRating")}>
          <option value="0">Any</option>
          <option value="3">3+</option>
          <option value="4">4+</option>
          <option value="4.5">4.5+</option>
        </select>
      </div>
    </div>
  );
}
