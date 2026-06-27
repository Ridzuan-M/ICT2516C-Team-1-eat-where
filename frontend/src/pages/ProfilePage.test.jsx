// Profile: prefills from the session user, validates the edit form, saves.
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import ProfilePage from "./ProfilePage.jsx";

const { api } = vi.hoisted(() => ({ api: { get: vi.fn(), put: vi.fn(), del: vi.fn() } }));
vi.mock("../api", () => ({ api }));

const { updateUser } = vi.hoisted(() => ({ updateUser: vi.fn() }));
vi.mock("../auth/AuthContext.jsx", () => ({
  useAuth: () => ({
    user: { user_id: 1, name: "Rachel", email: "rachel@example.com", bio: "hi", role: "reviewer" },
    updateUser,
  }),
}));

beforeEach(() => {
  api.get.mockReset();
  api.put.mockReset();
  updateUser.mockReset();
  api.get.mockResolvedValue([]); // no authored reviews
});

function renderPage() {
  render(
    <MemoryRouter>
      <ProfilePage />
    </MemoryRouter>,
  );
}

test("prefills the form from the session user", async () => {
  renderPage();
  expect(await screen.findByDisplayValue("Rachel")).toBeInTheDocument();
  expect(screen.getByDisplayValue("rachel@example.com")).toBeInTheDocument();
});

test("blocks save with an invalid email", async () => {
  renderPage();
  fireEvent.change(screen.getByLabelText(/^email$/i), { target: { value: "nope" } });
  fireEvent.click(screen.getByRole("button", { name: /save changes/i }));
  expect(await screen.findByText(/valid email/i)).toBeInTheDocument();
  expect(api.put).not.toHaveBeenCalled();
});

test("saves valid changes and updates auth state", async () => {
  api.put.mockResolvedValue({ user_id: 1, name: "Rachel R", email: "rachel@example.com" });
  renderPage();
  fireEvent.change(screen.getByLabelText(/^name$/i), { target: { value: "Rachel R" } });
  fireEvent.click(screen.getByRole("button", { name: /save changes/i }));
  await waitFor(() => expect(api.put).toHaveBeenCalled());
  expect(updateUser).toHaveBeenCalled();
});
