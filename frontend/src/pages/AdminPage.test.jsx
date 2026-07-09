// Admin: lists reviews + users, and removing a review calls the API + drops it.
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { AuthContext } from "../auth/AuthContext.jsx";
import AdminPage from "./AdminPage.jsx";

const mockAuthValue = { user: { user_id: 99, name: "Admin", role: "administrator" } };
const renderWithAuth = (ui) =>
  render(<AuthContext.Provider value={mockAuthValue}>{ui}</AuthContext.Provider>);

const { api } = vi.hoisted(() => ({ api: { get: vi.fn(), put: vi.fn(), del: vi.fn() } }));
vi.mock("../api", () => ({ api }));

beforeEach(() => {
  api.get.mockReset();
  api.put.mockReset();
  api.del.mockReset();
  api.get.mockImplementation((path) => {
    if (path === "/admin/reviews")
      return Promise.resolve([{ review_id: 1, rating: 5, review_text: "Spam spam", user_id: 9 }]);
    if (path === "/admin/users")
      return Promise.resolve([
        { user_id: 1, name: "Rachel", email: "r@e.com", role: "reviewer", status: "active" },
      ]);
    return Promise.resolve([]);
  });
  api.del.mockResolvedValue(null);
  api.put.mockResolvedValue({ ok: true });
});

test("lists reviews and users", async () => {
  renderWithAuth(<AdminPage />);
  expect(await screen.findByText("Spam spam")).toBeInTheDocument();
  expect(screen.getByText("Rachel")).toBeInTheDocument();
});

test("removing a review calls the API and drops the row", async () => {
  renderWithAuth(<AdminPage />);
  await screen.findByText("Spam spam");
  fireEvent.click(screen.getByRole("button", { name: /remove/i }));
  await waitFor(() => expect(api.del).toHaveBeenCalledWith("/reviews/1"));
  await waitFor(() => expect(screen.queryByText("Spam spam")).toBeNull());
});
