/** Display formatting. The UI uses the real rupee sign; PDFs use a text symbol. */

export const RUPEE = '\u20B9'

/** 1234567.5 -> "12,34,567.50" using Indian digit grouping. */
export function formatIndian(value: number | string | null | undefined): string {
  const n = typeof value === 'string' ? Number(value) : value
  if (n === null || n === undefined || Number.isNaN(n)) return '0.00'
  const negative = n < 0
  const fixed = Math.abs(n).toFixed(2)
  const [whole, decimals] = fixed.split('.')
  let grouped: string
  if (whole.length <= 3) {
    grouped = whole
  } else {
    const last3 = whole.slice(-3)
    let rest = whole.slice(0, -3)
    const parts: string[] = []
    while (rest.length > 2) {
      parts.unshift(rest.slice(-2))
      rest = rest.slice(0, -2)
    }
    if (rest) parts.unshift(rest)
    grouped = `${parts.join(',')},${last3}`
  }
  return `${negative ? '-' : ''}${grouped}.${decimals}`
}

export function money(value: number | string | null | undefined): string {
  return `${RUPEE} ${formatIndian(value)}`
}

/** Compact money for dashboard tiles: 1.2L, 48.4K. */
export function moneyShort(value: number | null | undefined): string {
  const n = value ?? 0
  const abs = Math.abs(n)
  const sign = n < 0 ? '-' : ''
  if (abs >= 10000000) return `${sign}${RUPEE} ${(abs / 10000000).toFixed(2)} Cr`
  if (abs >= 100000) return `${sign}${RUPEE} ${(abs / 100000).toFixed(2)} L`
  if (abs >= 1000) return `${sign}${RUPEE} ${(abs / 1000).toFixed(1)}K`
  return `${sign}${RUPEE} ${abs.toFixed(0)}`
}

/** ISO date (or date-time) -> DD-MM-YYYY, the format the business uses. */
export function formatDate(value?: string | null): string {
  if (!value) return '-'
  const datePart = value.slice(0, 10)
  const [y, m, d] = datePart.split('-')
  if (!y || !m || !d) return value
  return `${d}-${m}-${y}`
}

export function formatDateTime(value?: string | null): string {
  if (!value) return '-'
  const date = formatDate(value)
  const time = value.length >= 16 ? value.slice(11, 16) : ''
  return time ? `${date} ${time}` : date
}

/** Today in the yyyy-MM-dd form every date input and query parameter wants. */
export function isoToday(): string {
  const now = new Date()
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

export function isoMonthStart(): string {
  return `${isoToday().slice(0, 7)}-01`
}

export function isoDaysAgo(days: number): string {
  const d = new Date()
  d.setDate(d.getDate() - days)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

/** VEHICLE_RECEIVED -> "Vehicle received" */
export function prettyEnum(value?: string | null): string {
  if (!value) return ''
  const lower = value.toLowerCase().replace(/_/g, ' ')
  return lower.charAt(0).toUpperCase() + lower.slice(1)
}

export function quantity(value: number | string | null | undefined): string {
  const n = typeof value === 'string' ? Number(value) : value
  if (n === null || n === undefined || Number.isNaN(n)) return '0'
  return String(Number(n.toFixed(3)))
}

export function fileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

export function initials(name?: string): string {
  if (!name) return '?'
  return name.trim().split(/\s+/).slice(0, 2).map((p) => p[0]?.toUpperCase() ?? '').join('')
}
