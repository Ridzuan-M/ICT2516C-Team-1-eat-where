# Changelog

## 2026-07-10

### Minor frontend validation improvement

- Trim leading and trailing whitespace from email input before validation.
- Reject email addresses longer than 255 characters on the client.
- Reject passwords longer than 128 characters on the client; keep minimum length at 16 characters.
- Return "Email is required." for empty email input instead of a generic invalid-email message.
- Align frontend validation more closely with backend `UserCreate` rules (frontend is UX-only; the backend remains the authoritative validator and enforces all security requirements).
- These changes improve user experience by surfacing invalid input earlier and reducing unnecessary API requests; there are no backend or API behavior changes.

## 2026-07-09

### Authentication UX and validation improvements

- Cleared the password field after failed authentication attempts and when switching between login and registration modes.
- Cleared field-specific validation errors as users edit their input.
- Updated the password strength meter to align with the 16-character password policy.
- Sanitized email input by removing invisible Unicode characters (e.g. Word Joiner, Zero Width Space) before validation and submission to prevent authentication issues with pasted email addresses.
