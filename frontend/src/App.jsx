import { BrowserRouter, Routes, Route, Link } from "react-router-dom";
import HomePage from "./pages/HomePage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import ReviewsPage from "./pages/ReviewsPage.jsx";
import ProfilePage from "./pages/ProfilePage.jsx";

// Root component: app shell + client-side routing. Each route maps to a page
// in src/pages/ (see Report 1 §1.2). Add new routes here as pages are built.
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
          </nav>
        </header>
        <main>
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/reviews" element={<ReviewsPage />} />
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="*" element={<HomePage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
