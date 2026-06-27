// Role-aware navigation. Shows only the links the current user can use
// (SR-05/06 — UX layer; the route guard + server still enforce access).
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";

export default function NavBar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  async function handleLogout() {
    await logout();
    navigate("/");
  }

  return (
    <nav style={{ display: "flex", gap: "1rem", marginBottom: "1.5rem", alignItems: "center" }}>
      <Link to="/">Home</Link>
      <Link to="/reviews">Reviews</Link>
      {user && <Link to="/profile">Profile</Link>}
      {user?.role === "administrator" && <Link to="/admin">Admin</Link>}

      <span style={{ marginLeft: "auto" }} />

      {user ? (
        <>
          <span>Hi, {user.name}</span>
          <button type="button" onClick={handleLogout}>
            Log out
          </button>
        </>
      ) : (
        <Link to="/login">Login</Link>
      )}
    </nav>
  );
}
