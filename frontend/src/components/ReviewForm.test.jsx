// Validation test for the review form: blocks an empty submit and shows errors;
// submits rating + text when valid.
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import ReviewForm from "./ReviewForm.jsx";

test("blocks submit and shows errors when empty", async () => {
  const onSubmit = vi.fn();
  render(<ReviewForm onSubmit={onSubmit} />);

  fireEvent.click(screen.getByRole("button", { name: /post review/i }));

  expect(await screen.findByText(/rating must be 1 to 5/i)).toBeInTheDocument();
  expect(screen.getByText(/review is required/i)).toBeInTheDocument();
  expect(onSubmit).not.toHaveBeenCalled();
});

test("submits rating and text when valid", async () => {
  const onSubmit = vi.fn().mockResolvedValue({});
  render(<ReviewForm onSubmit={onSubmit} />);

  fireEvent.click(screen.getByRole("button", { name: /rate 5 stars/i }));
  fireEvent.change(screen.getByLabelText(/review/i), { target: { value: "Great food" } });
  fireEvent.click(screen.getByRole("button", { name: /post review/i }));

  await waitFor(() =>
    expect(onSubmit).toHaveBeenCalledWith({ rating: 5, review_text: "Great food" }),
  );
});
