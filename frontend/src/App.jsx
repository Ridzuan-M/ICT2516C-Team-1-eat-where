import { BrowserRouter, Routes, Route } from "react-router-dom";
import { AuthProvider } from "./auth/AuthContext.jsx";
import ProtectedRoute from "./routes/ProtectedRoute.jsx";
import NavBar from "./components/NavBar.jsx";
import styles from "./App.module.css";
import HomePage from "./pages/HomePage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import ReviewsPage from "./pages/ReviewsPage.jsx";
import RestaurantDetailPage from "./pages/RestaurantDetailPage.jsx";
import ProfilePage from "./pages/ProfilePage.jsx";
import AdminPage from "./pages/AdminPage.jsx";
import CreateRestaurantPage from "./pages/CreateRestaurantPage.jsx";
import AuditLogPage from "./pages/AuditLogPage.jsx";
import NotFoundPage from "./pages/NotFoundPage.jsx";

// App shell + client-side routing. AuthProvider makes the current user available
// app-wide; ProtectedRoute guards authenticated/role routes (UX — the server
// still enforces authorization). See docs/USER_JOURNEYS.md.
export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <div className={styles.page}>
          <NavBar />
          <main className={styles.main}>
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
              <Route
                path="/restaurants/new"
                element={
                  <ProtectedRoute roles={["merchant", "administrator"]}>
                    <CreateRestaurantPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/audit-log"
                element={
                  <ProtectedRoute roles={["administrator"]}>
                    <AuditLogPage />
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
