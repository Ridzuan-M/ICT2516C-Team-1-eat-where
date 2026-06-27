// Controlled search input. The parent (ReviewsPage) owns the value.
import styles from "./SearchBar.module.css";

export default function SearchBar({ value, onChange }) {
  return (
    <div className={styles.wrap}>
      <label htmlFor="search" className={styles.label}>
        Search restaurants
      </label>
      <input
        id="search"
        type="search"
        className={styles.input}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="e.g. chicken rice"
      />
    </div>
  );
}
