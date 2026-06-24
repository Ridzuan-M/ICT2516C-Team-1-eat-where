// Login / Register (Report 1 §1.2) — authentication. Placeholder pending
// implementation. Credentials are posted to /api/auth/login and
// /api/auth/register; the backend sets the JWT HttpOnly cookie (SR-02), so
// tokens are not stored in localStorage (SR-09).
export default function LoginPage() {
  return (
    <section>
      <h2>Login / Register</h2>
      <p>Authentication forms go here.</p>
    </section>
  );
}
