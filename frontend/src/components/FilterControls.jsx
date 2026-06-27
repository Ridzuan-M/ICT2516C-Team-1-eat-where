// Cuisine / location / rating filters (FR-RV02). Controlled by the parent.
export default function FilterControls({ filters, cuisines, onChange }) {
  const set = (key) => (e) => onChange({ ...filters, [key]: e.target.value });

  return (
    <div style={{ display: "flex", gap: "1rem", flexWrap: "wrap", marginBottom: "1rem" }}>
      <div>
        <label htmlFor="cuisine">Cuisine</label>
        <br />
        <select id="cuisine" value={filters.cuisine} onChange={set("cuisine")}>
          <option value="">All</option>
          {cuisines.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
      </div>

      <div>
        <label htmlFor="location">Location</label>
        <br />
        <input
          id="location"
          value={filters.location}
          onChange={set("location")}
          placeholder="e.g. Tampines"
        />
      </div>

      <div>
        <label htmlFor="minRating">Min rating</label>
        <br />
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
