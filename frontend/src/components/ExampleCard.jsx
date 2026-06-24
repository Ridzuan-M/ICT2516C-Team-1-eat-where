// Template component — replace with real components.
//
// React escapes interpolated values by default, which protects against XSS
// (SR-09). Never use dangerouslySetInnerHTML with user-supplied content.
export default function ExampleCard({ title, body }) {
  return (
    <section
      style={{
        border: "1px solid #eee",
        borderRadius: 12,
        padding: "1rem 1.5rem",
        maxWidth: 420,
      }}
    >
      <h2>{title}</h2>
      <p>{body}</p>
    </section>
  );
}
