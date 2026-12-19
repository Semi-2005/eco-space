import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'
import { getEnergy } from '../api/client'
import { istanbulToday, istanbulToUtc } from '../format'
import { usePolling } from '../hooks/usePolling'

const POLL_MS = 5_000
const COUNT_UP_MS = 1200

/** Bu ayın başından (İstanbul) şimdiye kadarki tasarruf. */
const loadMonth = (signal: AbortSignal) => getEnergy(istanbulToUtc(`${istanbulToday().slice(0, 8)}01`, '00:00'), signal)

/** Rakamı eski değerinden yenisine doğru saydırır; hareketi azaltmak isteyen kullanıcıda doğrudan yazar. */
function useCountUp(target: number) {
  const [value, setValue] = useState(0)
  const shown = useRef(0)

  useEffect(() => {
    const from = shown.current
    const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    let start: number | undefined
    let frame = requestAnimationFrame(function step(now) {
      start ??= now
      const progress = still ? 1 : Math.min(1, (now - start) / COUNT_UP_MS)
      shown.current = from + (target - from) * (1 - (1 - progress) ** 3)
      setValue(shown.current)
      if (progress < 1) frame = requestAnimationFrame(step)
    })
    return () => cancelAnimationFrame(frame)
  }, [target])

  return value
}

const lira = (value: number) => value.toLocaleString('tr-TR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

/** Sistemin bu ay boş sınıflarda önlediği tüketimin parasal karşılığı; cihazlar kapalı kaldıkça artar. */
export default function SavingsBanner() {
  const { data } = usePolling(loadMonth, POLL_MS)
  const total = data?.total.tl ?? 0
  const shown = useCountUp(total)
  // Yüklenene ya da ilk kapatmaya kadar "0 TL" göstermek yerine yer kaplamaz.
  if (!data || total === 0) return null

  return (
    <section className="savings" aria-label="Tasarruf">
      <p>
        Bu ay cebinizde kalan
        {/* Ekran okuyucu sayarken değişen rakamları değil, sonucu okusun. */}
        <strong className="visually-hidden">{lira(total)} TL</strong>
        <strong aria-hidden="true">{lira(shown)} TL</strong>
      </p>
      <p className="savings-more">
        {data.has_demo_data && <span>Örnek veri içerir</span>}
        <Link to="/enerji">Nasıl hesaplanıyor?</Link>
      </p>
    </section>
  )
}
