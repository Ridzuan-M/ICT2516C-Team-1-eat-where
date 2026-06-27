// Controlled search input. The parent (ReviewsPage) owns the value.
export default function SearchBar({ value, onChange }) {
  return (
    <div style={{ marginBottom: "0.75rem" }}>
      <label htmlFor="search">Search restaurants</label>
      <br />
      <input
        id="search"
        type="search"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="e.g. chicken rice"
      />
    </div>
  );
}
