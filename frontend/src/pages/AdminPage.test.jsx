// Admin: tabbed moderation. Reviews tab is default; Users/Restaurants tabs
// render on click. Removing a review calls the API and drops the row.
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { AuthContext } from "../auth/AuthContext.jsx";
import AdminPage from "./AdminPage.jsx";

const mockAuthValue = { user: { user_id: 99, name: "Admin", role: "administrator" } };
const renderWithAuth = (ui) =>
  render(<AuthContext.Provider value={mockAuthValue}>{ui}</AuthContext.Provider>);

const { api } = vi.hoisted(() => ({
  api: { get: vi.fn(), put: vi.fn(), del: vi.fn(), post: vi.fn() },
}));
vi.mock("../api", () => ({ api }));

beforeEach(() => {
  api.get.mockReset();
  api.put.mockReset();
  api.del.mockReset();
  api.post.mockReset();
  api.get.mockImplementation((path) => {
    if (path === "/admin/reviews")
      return Promise.resolve([{ review_id: 1, rating: 5, review_text: "Spam spam", user_id: 9 }]);
    if (path === "/admin/users")
      return Promise.resolve([
        { user_id: 1, name: "Rachel", email: "r@e.com", role: "reviewer", status: "active" },
      ]);
    if (path === "/admin/restaurants")
      return Promise.resolve([
        { restaurant_id: 1, restaurant_name: "Hidden Diner", cuisine_type: "Thai", location: "X", status: "hidden" },
      ]);
    return Promise.resolve([]);
  });
  api.del.mockResolvedValue(null);
  api.put.mockResolvedValue({ ok: true });
});

test("shows reviews on the default tab", async () => {
  renderWithAuth(<AdminPage />);
  expect(await screen.findByText("Spam spam")).toBeInTheDocument();
});

test("switching to the Users tab shows users", async () => {
  renderWithAuth(<AdminPage />);
  await screen.findByText("Spam spam");
  fireEvent.click(screen.getByRole("tab", { name: /users/i }));
  expect(await screen.findByText("Rachel")).toBeInTheDocument();
});

test("Restaurants tab unhides a hidden restaurant", async () => {
  renderWithAuth(<AdminPage />);
  await screen.findByText("Spam spam");
  fireEvent.click(screen.getByRole("tab", { name: /restaurants/i }));
  await screen.findByText("Hidden Diner");
  fireEvent.click(screen.getByRole("button", { name: /unhide/i }));
  await waitFor(() =>
    expect(api.put).toHaveBeenCalledWith("/restaurants/1", { status: "active" }),
  );
});

test("removing a review calls the API and drops the row", async () => {
  renderWithAuth(<AdminPage />);
  await screen.findByText("Spam spam");
  fireEvent.click(screen.getByRole("button", { name: /remove/i }));
  await waitFor(() => expect(api.del).toHaveBeenCalledWith("/reviews/1"));
  await waitFor(() => expect(screen.queryByText("Spam spam")).toBeNull());
});
