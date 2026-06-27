import { BrowserRouter, Routes, Route, Link } from "react-router-dom";
import { AuthProvider } from "./auth/AuthContext.jsx";
import ProtectedRoute from "./routes/ProtectedRoute.jsx";
import HomePage from "./pages/HomePage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import ReviewsPage from "./pages/ReviewsPage.jsx";
import RestaurantDetailPage from "./pages/RestaurantDetailPage.jsx";
import ProfilePage from "./pages/ProfilePage.jsx";
import AdminPage from "./pages/AdminPage.jsx";
import NotFoundPage from "./pages/NotFoundPage.jsx";

// App shell + client-side routing. AuthProvider makes the current user available
// app-wide; ProtectedRoute guards authenticated/role routes (UX — the server
// still enforces authorization). See docs/USER_JOURNEYS.md.
export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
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
              <Route
                path="/profile"
                element={
                  <ProtectedRoute>
                    <ProfilePage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin"
                element={
                  <ProtectedRoute roles={["administrator"]}>
                    <AdminPage />
                  </ProtectedRoute>
                }
              />
              <Route path="*" element={<NotFoundPage />} />
            </Routes>
          </main>
        </div>
      </AuthProvider>
    </BrowserRouter>
  );
}
