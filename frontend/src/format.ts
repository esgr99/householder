const euro = new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' })

export function formatEuro(amount: string | null): string {
  return amount === null ? '–' : euro.format(Number(amount))
}

/** "2026-12-05" -> "05.12.2026". Parsed by hand to avoid time-zone shifts. */
export function formatDate(isoDate: string | null): string {
  if (!isoDate) return '–'
  const [year, month, day] = isoDate.split('-')
  return `${day}.${month}.${year}`
}

const MONTHS = [
  'Januar', 'Februar', 'März', 'April', 'Mai', 'Juni',
  'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember',
]

export function formatMonth(isoDate: string): string {
  const [year, month] = isoDate.split('-')
  return `${MONTHS[Number(month) - 1]} ${year}`
}

/** German input ("12,99" or "12.99") -> API format ("12.99"); null if not a valid amount. */
export function parseEuroInput(value: string): string | null {
  const normalized = value.trim().replace(/\s|€/g, '').replace(',', '.')
  return /^\d{1,8}(\.\d{1,2})?$/.test(normalized) ? Number(normalized).toFixed(2) : null
}

/** API format ("12.99") -> German input ("12,99"). */
export function toEuroInput(amount: string | null): string {
  return amount === null ? '' : amount.replace('.', ',')
}
