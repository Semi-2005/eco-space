import { useEffect, useState, type ReactNode } from 'react'
import { getWeather, type Weather } from '../api/client'
import { formatClock, formatDate, formatNumber, formatShortDate } from '../format'
import { usePolling } from '../hooks/usePolling'

const WEATHER_POLL_MS = 10_000

const CLOUD = 'M7 18a4 4 0 0 1-.5-7.97 5.5 5.5 0 0 1 10.6-1.2A4.6 4.6 0 0 1 17 18Z'

const SUN = (
  <>
    <circle cx="12" cy="12" r="4.5" fill="currentColor" />
    <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
  </>
)
const MOON = <path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5Z" fill="currentColor" />

const CONDITIONS: Record<NonNullable<Weather['condition']>, { label: string; icon: ReactNode }> = {
  clear: { label: 'Açık', icon: SUN },
  partly: {
    label: 'Parçalı bulutlu',
    icon: (
      <>
        <path className="sun" d="M15 3v1.5M20.5 5.5l-1 1M10 5.2l1 1M21.5 11H20M11.5 9.5a3.6 3.6 0 0 1 7-1" />
        <path d="M6.5 20a3.6 3.6 0 0 1-.4-7.2 5 5 0 0 1 9.6-1A4.1 4.1 0 0 1 15.5 20Z" />
      </>
    ),
  },
  cloudy: { label: 'Bulutlu', icon: <path d={CLOUD} /> },
  fog: { label: 'Sisli', icon: <path d="M4 8h13M7 12h13M4 16h10M17 16h3" /> },
  rain: { label: 'Yağmurlu', icon: <path d={`${CLOUD}M8.5 20.5l-.7 1.8M12.5 20.5l-.7 1.8M16.5 20.5l-.7 1.8`} transform="translate(0 -2)" /> },
  snow: { label: 'Karlı', icon: <path d={`${CLOUD}M8 21.5h.01M12 23h.01M16 21.5h.01`} transform="translate(0 -2)" /> },
  storm: { label: 'Fırtınalı', icon: <path d={`${CLOUD}M12.5 13.5l-2.5 4h4l-2.5 4`} transform="translate(0 -1)" /> },
}

const THERMOMETER = <path d="M14 14.5V5a2 2 0 1 0-4 0v9.5a4 4 0 1 0 4 0ZM12 9v8" />
const CALENDAR = <path d="M4 6.5h16V20H4ZM4 10.5h16M8 4v4M16 4v4" />
const CLOCK = <path d="M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18ZM12 7.5V12l3 2" />

function Icon({ className = '', children }: { className?: string; children: ReactNode }) {
  return (
    <svg className={className} viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {children}
    </svg>
  )
}

function WeatherNow() {
  const { data } = usePolling(getWeather, WEATHER_POLL_MS)
  if (!data || data.outside_c === null) return null

  const sky = data.condition && CONDITIONS[data.condition]
  const night = data.condition === 'clear' && !data.is_day
  const label = sky ? (night ? 'Açık gece' : sky.label) : 'Elle girilen sıcaklık'
  return (
    <span className="info-item" title={label}>
      <Icon className="weather-icon">{night ? MOON : (sky?.icon ?? THERMOMETER)}</Icon>
      <span className="visually-hidden">Hava: {label}, </span>
      {formatNumber(data.outside_c, 0)} °C
    </span>
  )
}

function Clock() {
  const [now, setNow] = useState(() => new Date())

  useEffect(() => {
    const timer = window.setInterval(() => setNow(new Date()), 1000)
    return () => window.clearInterval(timer)
  }, [])

  return (
    <>
      <span className="info-item">
        <Icon className="info-extra">{CALENDAR}</Icon>
        <span className="info-extra">{formatDate(now)}</span>
        <span className="info-short" aria-hidden="true">
          {formatShortDate(now)}
        </span>
      </span>
      <span className="info-item">
        <Icon className="info-extra">{CLOCK}</Icon>
        <time dateTime={now.toISOString()}>{formatClock(now)}</time>
      </span>
    </>
  )
}

/** Üst menünün köşesi: dış sıcaklık (klimanın kullandığı değer), tarih ve İstanbul saati. */
export default function StatusInfo() {
  return (
    <div className="topbar-info">
      <WeatherNow />
      <Clock />
    </div>
  )
}
