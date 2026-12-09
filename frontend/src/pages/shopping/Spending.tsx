import { useEffect, useState } from 'react'
import { api, type Period, type SpendingReport } from '../../api'
import { formatDate, formatEuro, formatMonth } from '../../format'
import { useAsyncAction } from '../../useAsync'

const PERIODS: { value: Period; label: string }[] = [
  { value: 'week', label: 'Woche' },
  { value: 'month', label: 'Monat' },
  { value: 'year', label: 'Jahr' },
]

function bucketLabel(periodStart: string, period: Period): string {
  if (period === 'week') return `Woche ab ${formatDate(periodStart)}`
  if (period === 'month') return formatMonth(periodStart)
  return periodStart.slice(0, 4)
}

export default function Spending() {
  const [period, setPeriod] = useState<Period>('month')
  const [report, setReport] = useState<SpendingReport | null>(null)
  const { run, error } = useAsyncAction()

  useEffect(() => {
    run(async () => setReport(await api.spending(period)))
  }, [run, period])

  const buckets = report?.period === period ? report.buckets : []
  const max = Math.max(...buckets.map((b) => Number(b.total)), 0)

  return (
    <section className="card">
      <div className="segmented" role="group" aria-label="Zeitraum">
        {PERIODS.map((p) => (
          <button
            key={p.value}
            className={p.value === period ? 'active' : undefined}
            aria-pressed={p.value === period}
            onClick={() => setPeriod(p.value)}
          >
            {p.label}
          </button>
        ))}
      </div>

      {error && <p className="error">{error}</p>}

      {report?.period === period && buckets.length === 0 ? (
        <p className="muted">Noch keine bestätigten Kassenbons.</p>
      ) : (
        <ul className="spending-list">
          {buckets.map((bucket) => (
            <li key={bucket.period_start}>
              <div className="spending-row">
                <span>{bucketLabel(bucket.period_start, period)}</span>
                <strong>{formatEuro(bucket.total)}</strong>
              </div>
              <div className="bar">
                <div style={{ width: `${max ? (Number(bucket.total) / max) * 100 : 0}%` }} />
              </div>
              <span className="muted small">
                {bucket.receipt_count} {bucket.receipt_count === 1 ? 'Einkauf' : 'Einkäufe'}
              </span>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
