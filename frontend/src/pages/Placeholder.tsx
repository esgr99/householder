export default function Placeholder({ title }: { title: string }) {
  return (
    <section className="card">
      <h2>{title}</h2>
      <p className="muted">Dieser Bereich ist noch in Planung.</p>
    </section>
  )
}
