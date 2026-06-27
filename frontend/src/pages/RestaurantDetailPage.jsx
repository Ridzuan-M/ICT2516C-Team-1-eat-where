// Restaurant detail (Report 1 §1.2 Reviews; FR-RV01, FR-RV03).
// One restaurant: its reviews, an embedded map, and the write/edit-review form
// (form is a component here, not a separate route). Placeholder pending
// implementation. The restaurant id comes from the route (/restaurants/:id);
// data is fetched from /api/restaurants/:id and /api/reviews?restaurant_id=:id.
import { useParams } from "react-router-dom";

export default function RestaurantDetailPage() {
  const { id } = useParams();
  return (
    <section>
      <h2>Restaurant</h2>
      <p>Details, reviews, and map for restaurant #{id}.</p>
    </section>
  );
}
