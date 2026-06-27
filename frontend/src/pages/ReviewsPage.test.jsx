// Component test: lists restaurants from the API and filters them by search.
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import ReviewsPage from "./ReviewsPage.jsx";

const { api } = vi.hoisted(() => ({ api: { get: vi.fn() } }));
vi.mock("../api", () => ({ api }));

const data = [
  { restaurant_id: 1, restaurant_name: "Tampines Tom Yum", cuisine_type: "Thai", location: "Tampines", rating: 4.8, description: "x" },
  { restaurant_id: 2, restaurant_name: "Clementi Chicken Rice", cuisine_type: "Singaporean", location: "Clementi", rating: 4.2, description: "y" },
];

beforeEach(() => {
  api.get.mockReset();
  api.get.mockResolvedValue(data);
});

function renderPage() {
  render(
    <MemoryRouter>
      <ReviewsPage />
    </MemoryRouter>,
  );
}

test("lists restaurants from the API", async () => {
  renderPage();
  expect(await screen.findByText("Tampines Tom Yum")).toBeInTheDocument();
  expect(screen.getByText("Clementi Chicken Rice")).toBeInTheDocument();
});

test("search narrows the list", async () => {
  renderPage();
  await screen.findByText("Tampines Tom Yum");

  fireEvent.change(screen.getByLabelText(/search restaurants/i), {
    target: { value: "chicken" },
  });

  await waitFor(() => {
    expect(screen.queryByText("Tampines Tom Yum")).toBeNull();
    expect(screen.getByText("Clementi Chicken Rice")).toBeInTheDocument();
  });
});
