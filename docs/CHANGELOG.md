# Changelog

## 2026-07-09
### — Login/Register password hygiene fix

- **Area:** `frontend/src/pages/LoginPage.jsx`
- **Change:** Clear only the password input after a failed login or registration attempt, and when switching between login and register modes.
- **Why:** Improves security hygiene by removing sensitive input from component state while preserving non-sensitive fields such as email, name, and role.
- **Behavior:** The password field is reset on auth failure and mode switch; the rest of the form state remains intact.
- **Validation:** Confirm the password field becomes empty after:
  - failed login
  - failed registration
  - switching between "Log in" and "Create account" modes

This is a minor frontend UX/security hardening patch.

### — Authentication form validation responsiveness

- **Area:** `frontend/src/pages/LoginPage.jsx`
- **Change:** Clear the validation error for a field immediately when the user edits it and remove generic server auth errors on input change.
- **Why:** Makes authentication feedback feel more responsive and prevents stale validation messages from persisting while the user corrects input.
- **Behavior:** Field errors disappear as the user types; validation still runs on submit as before.

### — Password strength meter threshold update

- **Area:** `frontend/src/pages/LoginPage.jsx`
- **Change:** Updated the password strength meter so the "Very strong" state is shown for passwords that are at least 16 characters long.
- **Why:** Aligns the visual strength indicator with the new password-length requirement and makes the feedback more intuitive.
- **Behavior:** Passwords of 16+ characters now display as "Very strong"; shorter passwords remain in the "Strong" range unless they fall below the entropy threshold.

### — Email sanitization for login and registration

- **Area:** `frontend/src/pages/LoginPage.jsx`, `frontend/src/lib/validation.js`
- **Change:** Strip invisible Unicode formatting characters such as Word Joiner and Zero Width Space from email input before client-side validation and before sending it to the backend.
- **Why:** Prevents valid email addresses copied from external sources from being rejected by validation or authentication flows because of hidden characters.
- **Behavior:** Login and registration now use sanitized email values consistently, improving compatibility with pasted addresses.
