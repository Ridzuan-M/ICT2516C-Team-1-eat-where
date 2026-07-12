import { render, screen } from "@testing-library/react";
import ErrorMessage from "./ErrorMessage.jsx";

test("displays the provided error message", () => {
  render(<ErrorMessage message="Something went wrong" />);

  const error = screen.getByRole("alert");

  expect(error).toHaveTextContent("Something went wrong");
  expect(error).toHaveAttribute("aria-live", "polite");
});

test("renders nothing when no message is provided", () => {
  const { container } = render(<ErrorMessage />);

  expect(container).toBeEmptyDOMElement();
});

test("uses the provided id", () => {
  render(<ErrorMessage id="login-error" message="Login failed" />);

  expect(screen.getByRole("alert")).toHaveAttribute("id", "login-error");
});