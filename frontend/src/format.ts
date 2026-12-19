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
