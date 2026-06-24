// Template test — replace with real component tests.
import { render, screen } from "@testing-library/react";
import ExampleCard from "./ExampleCard.jsx";

test("renders the title and body", () => {
  render(<ExampleCard title="Hello" body="World" />);
  expect(screen.getByRole("heading", { name: "Hello" })).toBeInTheDocument();
  expect(screen.getByText("World")).toBeInTheDocument();
});
