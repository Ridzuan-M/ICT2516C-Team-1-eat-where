# Changelog

## 2026-07-09

### Authentication UX and validation improvements

- Cleared the password field after failed authentication attempts and when switching between login and registration modes.
- Cleared field-specific validation errors as users edit their input.
- Updated the password strength meter to align with the 16-character password policy.
- Sanitized email input by removing invisible Unicode characters (e.g. Word Joiner, Zero Width Space) before validation and submission to prevent authentication issues with pasted email addresses.
