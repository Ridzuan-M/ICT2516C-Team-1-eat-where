import { email, password, rating, required } from "./validation";

test("email validator", () => {
  expect(email("a@b.com")).toBeNull();
  expect(email("nope")).toMatch(/valid email/);
  expect(email("user\u200b@example.com")).toBeNull();
  expect(email("user\u2060@example.com")).toBeNull();
});

test("password validator", () => {
  expect(password("StrongPassword123!")).toBeNull();
  expect(password("short")).toMatch(/16 characters/);
  expect(password("a".repeat(129))).toMatch(/128 characters/);
});

test("rating validator", () => {
  expect(rating(5)).toBeNull();
  expect(rating(0)).toMatch(/1 to 5/);
  expect(rating(6)).toMatch(/1 to 5/);
});

test("required validator", () => {
  expect(required("x")).toBeNull();
  expect(required("")).toMatch(/required/);
});
