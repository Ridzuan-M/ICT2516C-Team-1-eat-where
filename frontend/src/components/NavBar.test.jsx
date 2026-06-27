// Verifies role-aware nav: links appear only for the roles that may use them.
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import NavBar from "./NavBar.jsx";

const { auth } = vi.hoisted(() => ({ auth: { value: null } }));
vi.mock("../auth/AuthContext.jsx", () => ({ useAuth: () => auth.value }));

function renderNav() {
  render(
    <MemoryRouter>
      <NavBar />
    </MemoryRouter>,
  );
}

test("guest sees Login, not Profile or Admin", () => {
  auth.value = { user: null, logout: vi.fn() };
  renderNav();
  expect(screen.getByRole("link", { name: /login/i })).toBeInTheDocument();
  expect(screen.queryByRole("link", { name: /profile/i })).toBeNull();
  expect(screen.queryByRole("link", { name: /admin/i })).toBeNull();
});

test("reviewer sees Profile but NOT Admin", () => {
  auth.value = { user: { name: "Rachel", role: "reviewer" }, logout: vi.fn() };
  renderNav();
  expect(screen.getByRole("link", { name: /profile/i })).toBeInTheDocument();
  expect(screen.queryByRole("link", { name: /admin/i })).toBeNull();
});

test("administrator sees the Admin link", () => {
  auth.value = { user: { name: "Aisha", role: "administrator" }, logout: vi.fn() };
  renderNav();
  expect(screen.getByRole("link", { name: /admin/i })).toBeInTheDocument();
});
