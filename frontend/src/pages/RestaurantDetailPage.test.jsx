// Renders the restaurant + its reviews. MapView is mocked (Leaflet doesn't run
// in jsdom); api + useAuth are mocked so we test the page logic in isolation.
import { render, screen } from "@testing-library/react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import RestaurantDetailPage from "./RestaurantDetailPage.jsx";

const { api } = vi.hoisted(() => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), del: vi.fn() },
}));
vi.mock("../api", () => ({ api }));
vi.mock("../components/MapView.jsx", () => ({ default: () => <div data-testid="map" /> }));
vi.mock("../auth/AuthContext.jsx", () => ({ useAuth: () => ({ user: null }) }));

beforeEach(() => {
  api.get.mockReset();
  api.get.mockImplementation((path) => {
    if (path === "/restaurants/1")
      return Promise.resolve({
        restaurant_id: 1,
        restaurant_name: "Tampines Tom Yum",
        cuisine_type: "Thai",
        location: "Tampines",
        avg_rating: 4.8,
        description: "Spicy and cheap.",
        lat: 1.35,
        lng: 103.9,
      });
    if (path.startsWith("/reviews"))
      return Promise.resolve([
        { review_id: 1, restaurant_id: 1, user_id: 1, rating: 5, review_text: "Best tom yum", status: "published" },
      ]);
    return Promise.resolve(null);
  });
});

function renderPage() {
  render(
    <MemoryRouter initialEntries={["/restaurants/1"]}>
      <Routes>
        <Route path="/restaurants/:id" element={<RestaurantDetailPage />} />
      </Routes>
    </MemoryRouter>,
  );
}

test("shows the restaurant and its reviews", async () => {
  renderPage();
  expect(await screen.findByText("Tampines Tom Yum")).toBeInTheDocument();
  expect(screen.getByText(/best tom yum/i)).toBeInTheDocument();
  // guest (user: null) sees the prompt, not the write form
  expect(screen.getByRole("link", { name: /log in/i })).toBeInTheDocument();
});
