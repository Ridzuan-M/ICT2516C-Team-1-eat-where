// Component test: proves client-side validation fires in the UI and that a
// valid submit calls login(). useAuth is mocked so we test the form in isolation.
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import LoginPage from "./LoginPage.jsx";

const { login, register } = vi.hoisted(() => ({ login: vi.fn(), register: vi.fn() }));
const VALID_PASSWORD = "longenoughpassword";

vi.mock("../auth/AuthContext.jsx", () => ({
  useAuth: () => ({ login, register, user: null, loading: false }),
}));

beforeEach(() => {
  login.mockReset();
  register.mockReset();
});

function renderPage() {
  render(
    <MemoryRouter>
      <LoginPage />
    </MemoryRouter>,
  );
}

test("blocks login and shows an error for an invalid email", async () => {
  renderPage();
  fireEvent.change(screen.getByLabelText(/email/i), { target: { value: "nope" } });
  fireEvent.change(screen.getByLabelText(/password/i), { target: { value: VALID_PASSWORD } });
  fireEvent.click(screen.getByRole("button", { name: /log in/i }));

  expect(await screen.findByText(/valid email/i)).toBeInTheDocument();
  expect(login).not.toHaveBeenCalled();
});

test("calls login with valid credentials", async () => {
  login.mockResolvedValueOnce({ user_id: 1 });
  renderPage();
  fireEvent.change(screen.getByLabelText(/email/i), { target: { value: "a@b.com" } });
  fireEvent.change(screen.getByLabelText(/password/i), { target: { value: VALID_PASSWORD } });
  fireEvent.click(screen.getByRole("button", { name: /log in/i }));

  await waitFor(() => expect(login).toHaveBeenCalledWith("a@b.com", VALID_PASSWORD));
});
