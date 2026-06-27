// Admin / Moderation (Report 1 §1.2; FR-AM04, FR-RV01) — administrators only.
// Moderation queue, review removal, user/role management, reports. Placeholder
// pending implementation. This is a role-gated route (see ProtectedRoute when
// auth lands); the server enforces admin authorization (SR-06) regardless of UI.
export default function AdminPage() {
  return (
    <section>
      <h2>Admin / Moderation</h2>
      <p>Moderation queue, user management, and reports.</p>
    </section>
  );
}
