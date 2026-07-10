// Role-aware navigation. Shows only the links the current user can use
// (SR-05/06 — UX layer; the route guard + server still enforce access).
import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";
import styles from "./NavBar.module.css";

const linkClass = ({ isActive }) =>
  isActive ? `${styles.link} ${styles.linkActive}` : styles.link;

export default function NavBar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  async function handleLogout() {
    await logout();
    navigate("/");
  }

  return (
    <nav className={styles.nav}>
      <Link to="/" className={styles.brand}>
        <img src="/EatWhereLogo.png" alt="Eat Where? Logo" className={styles.logo} />
        <span className={styles.brandText}>Eat Where?</span>
      </Link>

      <NavLink to="/" end className={linkClass}>
        Home
      </NavLink>
      <NavLink to="/reviews" className={linkClass}>
        Reviews
      </NavLink>
      {user && (
        <NavLink to="/profile" className={linkClass}>
          Profile
        </NavLink>
      )}
      {(user?.role === "merchant" || user?.role === "administrator") && (
        <NavLink to="/restaurants/new" className={linkClass}>
          Add Restaurant
        </NavLink>
      )}
      {user?.role === "administrator" && (
        <NavLink to="/admin" className={linkClass}>
          Admin
        </NavLink>
      )}
      {user?.role === "administrator" && (
        <NavLink to="/audit-log" className={linkClass}>
          Audit Log
        </NavLink>
      )}

      <span className={styles.spacer} />

      {user ? (
        <>
          <span className={styles.greeting}>Hi, {user.name}</span>
          <button type="button" onClick={handleLogout}>
            Log out
          </button>
        </>
      ) : (
        <NavLink to="/login" className={linkClass}>
          Login
        </NavLink>
      )}
    </nav>
  );
}
