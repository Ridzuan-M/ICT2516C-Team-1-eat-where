// Home: shows the hero and the top-rated restaurants from the API.
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import HomePage from "./HomePage.jsx";

const { api } = vi.hoisted(() => ({ api: { get: vi.fn() } }));
vi.mock("../api", () => ({ api }));

beforeEach(() => {
  api.get.mockReset();
  api.get.mockResolvedValue([
    { restaurant_id: 1, restaurant_name: "Top Spot", cuisine_type: "Thai", location: "X", rating: 4.9, description: "y" },
    { restaurant_id: 2, restaurant_name: "Second Spot", cuisine_type: "Y", location: "Z", rating: 4.1, description: "w" },
  ]);
});

test("shows the hero and top-rated restaurants", async () => {
  render(
    <MemoryRouter>
      <HomePage />
    </MemoryRouter>,
  );
  expect(screen.getByText(/find your next great meal/i)).toBeInTheDocument();
  expect(await screen.findByText("Top Spot")).toBeInTheDocument();
});
