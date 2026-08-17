export function EmptyState({ title, message }) {
  return (
    <section className="empty-state" aria-labelledby="empty-state-title">
      <p className="section-label">DEVELOPMENT PLACEHOLDER</p>
      <h2 id="empty-state-title">{title}</h2>
      <p>{message}</p>
    </section>
  )
}
