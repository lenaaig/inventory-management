// Shared money formatter for restocking views. Amounts are NOT converted;
// the existing approach (currency symbol only) is kept. Returns the number
// part only; callers prepend the symbol.
const cache = new Map()

export function formatMoney(amount, locale, currency) {
  const loc = locale === 'ja' ? 'ja-JP' : 'en-US'
  // JPY has no minor unit, so show 0 fraction digits; otherwise 2
  const digits = currency === 'JPY' ? 0 : 2
  const key = `${loc}:${digits}`
  if (!cache.has(key)) {
    cache.set(key, new Intl.NumberFormat(loc, { minimumFractionDigits: digits, maximumFractionDigits: digits }))
  }
  const n = Number(amount)
  return cache.get(key).format(Number.isFinite(n) ? n : 0)
}
