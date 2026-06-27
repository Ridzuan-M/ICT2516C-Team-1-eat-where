// Route guard. Redirects to /login if not authenticated; if `roles` is given,
// redirects home when the user's role isn't allowed.
//
// IMPORTANT: this is UX only. The server enforces real authorization on every
// request (SR-05/06/07) — never rely on the client to keep anyone out.
import { Navigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";

export default function ProtectedRoute({ children, roles }) {
  const { user, loading } = useAuth();

  if (loading) return null; // could render a spinner
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) return <Navigate to="/" replace />;
  return children;
}
