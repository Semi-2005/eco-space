const timeFormat = new Intl.DateTimeFormat('tr-TR', {
  timeZone: 'Europe/Istanbul',
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
})

const numberFormat = new Intl.NumberFormat('tr-TR', { maximumFractionDigits: 1 })

/** UTC zamanı İstanbul saatiyle gösterir. */
export const formatTime = (value: string | Date) => timeFormat.format(new Date(value))

export const formatNumber = (value: number) => numberFormat.format(value)

const dateFormat = new Intl.DateTimeFormat('tr-TR', {
  timeZone: 'Europe/Istanbul',
  weekday: 'short',
  day: 'numeric',
  month: 'long',
})

const clockFormat = new Intl.DateTimeFormat('tr-TR', { timeZone: 'Europe/Istanbul', hour: '2-digit', minute: '2-digit' })

/** "20 Aralık Paz" gibi, İstanbul saatiyle. */
export const formatDate = (value: string | Date) => dateFormat.format(new Date(value))

/** "09:30" gibi, İstanbul saatiyle (saniyesiz). */
export const formatClock = (value: string | Date) => clockFormat.format(new Date(value))

/** Bugünün İstanbul'daki tarihi, `<input type="date">` biçiminde (YYYY-MM-DD). */
export const istanbulToday = () => new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Istanbul' }).format(new Date())

/**
 * Formdaki İstanbul tarih ve saatini UTC ISO zamanına çevirir. Türkiye 2016'dan beri
 * yaz saati uygulamıyor, fark her zaman +03:00. Tarayıcının kendi saat dilimi önemli değil.
 */
export const istanbulToUtc = (date: string, time: string) => new Date(`${date}T${time}:00+03:00`).toISOString()
