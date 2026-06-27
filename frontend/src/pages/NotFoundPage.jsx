// 404 — shown for any unknown route.
import { Link } from "react-router-dom";

export default function NotFoundPage() {
  return (
    <section>
      <h2>Page not found</h2>
      <p>
        That page doesn’t exist. <Link to="/">Go home</Link>.
      </p>
    </section>
  );
}
