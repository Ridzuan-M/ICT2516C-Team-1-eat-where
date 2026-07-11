// Shared client-side validators (SR-04). UX only — the server re-validates
// everything authoritatively. Each returns an error string, or null if valid.

export function required(value, label = "This field") {
  return value && String(value).trim() ? null : `${label} is required.`;
}

export function email(value) {
  const normalized = String(value || "")
    .replace(/[\u200B-\u200D\u2060\uFEFF]/g, "")
    .trim();

  if (!normalized) return "Email is required.";
  if (normalized.length > 255) return "Email must be 255 characters or fewer.";

  const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return re.test(normalized) ? null : "Enter a valid email address.";
}

export function password(value) {
  const len = String(value || "").length;
  if (len < 16) return "Password must be at least 16 characters.";
  if (len > 128) return "Password must be 128 characters or fewer.";
  return null;
}


export function rating(value) {
  const n = Number(value);
  return Number.isInteger(n) && n >= 1 && n <= 5 ? null : "Rating must be 1 to 5.";
}

export function maxLength(value, max, label = "This field") {
  return String(value || "").length <= max
    ? null
    : `${label} must be ${max} characters or fewer.`;
}
