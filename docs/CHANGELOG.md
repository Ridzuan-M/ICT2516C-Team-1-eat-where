# Changelog

## 2026-07-10

### Minor frontend validation improvement

- Trim leading and trailing whitespace from email input before validation.
- Reject email addresses longer than 255 characters on the client.
- Reject passwords longer than 128 characters on the client; keep minimum length at 16 characters.
- Return "Email is required." for empty email input instead of a generic invalid-email message.
- Align frontend validation more closely with backend `UserCreate` rules (frontend is UX-only; the backend remains the authoritative validator and enforces all security requirements).
- These changes improve user experience by surfacing invalid input earlier and reducing unnecessary API requests; there are no backend or API behavior changes.

### Minor backend validation enhancement

- Trim leading/trailing whitespace from names in `UserCreate` before validation and storage.
- Trim whitespace and normalize email addresses to lowercase in `UserCreate` before validation.
- Trim whitespace and normalize email addresses to lowercase in `UserLogin` before authentication.
- Trim names and normalize email addresses consistently in `UserUpdate`.
- These normalizations improve data consistency and prevent duplicate email variations caused by whitespace or casing; they align backend behavior with the frontend UX.
- No API contract changes and no database schema changes — this is an internal validation/normalization improvement only.

### Registration UX improvement

- Show a field-specific validation message when a registration email is already registered (HTTP 409 Conflict) instead of a generic authentication error.
- Clear the password field after a failed registration attempt while preserving the user's non-sensitive input (e.g., name and email), allowing correction without re-entering all information.
- This is a user experience and validation improvement; there are no API contract or backend behavior changes.

### Test maintenance

- Updated frontend and backend tests to match the current password validation rule requiring at least 16 characters.
- Added a valid 16+ character password case to the frontend validator test and replaced outdated passwords such as `longenough` and `Securepass123` with current test values.
- Adjusted expectations from the old 8-character rule to the current 16-character rule.
- This is a test-only change with no runtime behavior impact.

## 2026-07-09

### Authentication UX and validation improvements

- Cleared the password field after failed authentication attempts and when switching between login and registration modes.
- Cleared field-specific validation errors as users edit their input.
- Updated the password strength meter to align with the 16-character password policy.
- Sanitized email input by removing invisible Unicode characters (e.g. Word Joiner, Zero Width Space) before validation and submission to prevent authentication issues with pasted email addresses.
