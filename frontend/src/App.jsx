import { BrowserRouter, Routes, Route, Link } from "react-router-dom";
import HomePage from "./pages/HomePage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import ReviewsPage from "./pages/ReviewsPage.jsx";
import RestaurantDetailPage from "./pages/RestaurantDetailPage.jsx";
import ProfilePage from "./pages/ProfilePage.jsx";
import AdminPage from "./pages/AdminPage.jsx";
import NotFoundPage from "./pages/NotFoundPage.jsx";

// Root component: app shell + client-side routing. Each route maps to a page
// in src/pages/ (see Report 1 §1.2 and docs/USER_JOURNEYS.md). Role-gated
// routes (Profile, Admin) will use a ProtectedRoute wrapper once auth lands.
export default function App() {
  return (
    <BrowserRouter>
      <div style={{ fontFamily: "system-ui, sans-serif", padding: "2rem" }}>
        <header>
          <h1>🍜 Eat Where?</h1>
          <nav style={{ display: "flex", gap: "1rem", marginBottom: "1.5rem" }}>
            <Link to="/">Home</Link>
            <Link to="/login">Login</Link>
            <Link to="/reviews">Reviews</Link>
            <Link to="/profile">Profile</Link>
            <Link to="/admin">Admin</Link>
          </nav>
        </header>
        <main>
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/reviews" element={<ReviewsPage />} />
            <Route path="/restaurants/:id" element={<RestaurantDetailPage />} />
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="/admin" element={<AdminPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
