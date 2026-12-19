import { locale, t } from './i18n'

const timeFormat = new Intl.DateTimeFormat(locale, {
  timeZone: 'Europe/Istanbul',
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
})

/** UTC zamanı İstanbul saatiyle gösterir. */
export const formatTime = (value: string | Date) => timeFormat.format(new Date(value))

export const formatNumber = (value: number, maximumFractionDigits = 1) =>
  value.toLocaleString(locale, { maximumFractionDigits })

/** "2 sa 10 dk" gibi. */
export function formatDuration(minutes: number) {
  if (minutes > 0 && minutes < 1) return t('1 dk altı', 'under 1 min')
  const total = Math.floor(minutes)
  const hours = Math.floor(total / 60)
  const rest = total % 60
  if (hours === 0) return t(`${rest} dk`, `${rest} min`)
  return rest === 0 ? t(`${hours} sa`, `${hours} h`) : t(`${hours} sa ${rest} dk`, `${hours} h ${rest} min`)
}

const dateFormat = new Intl.DateTimeFormat(locale, {
  timeZone: 'Europe/Istanbul',
  weekday: 'short',
  day: 'numeric',
  month: 'long',
})

const clockFormat = new Intl.DateTimeFormat(locale, { timeZone: 'Europe/Istanbul', hour: '2-digit', minute: '2-digit' })

/** "20 Aralık Paz" gibi, İstanbul saatiyle. */
export const formatDate = (value: string | Date) => dateFormat.format(new Date(value))

const shortDateFormat = new Intl.DateTimeFormat(locale, { timeZone: 'Europe/Istanbul', day: 'numeric', month: 'short' })

/** "20 Ara" gibi; dar ekran için. */
export const formatShortDate = (value: string | Date) => shortDateFormat.format(new Date(value))

/** Bugünse "09:30:05", değilse "20 Aralık Paz 09:30". */
export const formatMoment = (value: string | Date) =>
  formatDate(value) === formatDate(new Date()) ? formatTime(value) : `${formatDate(value)} ${formatClock(value)}`

/** "09:30" gibi, İstanbul saatiyle (saniyesiz). */
export const formatClock = (value: string | Date) => clockFormat.format(new Date(value))

/** Bugünün İstanbul'daki tarihi, `<input type="date">` biçiminde (YYYY-MM-DD). */
export const istanbulToday = () => new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Istanbul' }).format(new Date())

/**
 * Formdaki İstanbul tarih ve saatini UTC ISO zamanına çevirir. Türkiye 2016'dan beri
 * yaz saati uygulamıyor, fark her zaman +03:00. Tarayıcının kendi saat dilimi önemli değil.
 */
export const istanbulToUtc = (date: string, time: string) => new Date(`${date}T${time}:00+03:00`).toISOString()
