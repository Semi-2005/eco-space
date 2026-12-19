import type { Room } from '../api/client'
import { t } from '../i18n'

const CENTER = 100
const BASE = 148
const TIER_RADIUS = 76
const PEOPLE_RADIUS = 60
const MIN_TIERS = 3

/** Yarım dairenin `from`–`to` (0 sol uç, 1 sağ uç) arasındaki parçası. */
function arc(radius: number, from: number, to: number) {
  const point = (at: number) => {
    const angle = Math.PI * (1 - at)
    return `${(CENTER + Math.cos(angle) * radius).toFixed(2)} ${(BASE - Math.sin(angle) * radius).toFixed(2)}`
  }
  return `M${point(from)}A${radius} ${radius} 0 0 1 ${point(to)}`
}

/** Klimanın kademesi dıştaki ince yayda: kademe sayısı kadar parça, çalışan kademeye kadar renkli. */
function TierArc({ tier }: { tier: number }) {
  const count = Math.max(MIN_TIERS, tier)
  return Array.from({ length: count }, (_, i) => (
    <path
      key={i}
      className={i < tier ? 'tier on' : 'tier'}
      d={arc(TIER_RADIUS, (i + 0.06) / count, (i + 0.94) / count)}
    />
  ))
}

/**
 * Kartın çizimi: tavanda lamba ve ışık huzmesi, duvarda klima, ortada doluluk yayı ve kişi sayısı.
 * Durumu bilinmeyen cihaz çizilmez. Süs sayılır; aynı bilgiler kartta yazıyla da vardır.
 */
export default function RoomScene({ room }: { room: Room }) {
  const { count, capacity, light, ac } = room
  const ratio = count !== null && capacity > 0 ? Math.min(1, count / capacity) : 0

  return (
    <svg className="scene" viewBox="0 0 200 160" aria-hidden="true">
      {light && (
        <>
          <path className="beam" d="M74 9H126L188 160H12Z" />
          <rect className="lamp" x="70" y="0" width="60" height="9" rx="3" />
        </>
      )}
      {ac && (
        <>
          <rect className="unit" x="150" y="13" width="36" height="13" rx="4" />
          <path className="unit-slot" d="M156 22h24" />
          {ac.on && (
            <g className="breeze">
              {[157, 168, 179].map((x) => (
                <path key={x} d={`M${x} 31q-4 4 0 8t0 8`} />
              ))}
            </g>
          )}
          <TierArc tier={ac.on ? (ac.tier ?? 0) : 0} />
        </>
      )}
      <path className={count === null ? 'track unknown' : 'track'} d={arc(PEOPLE_RADIUS, 0, 1)} />
      {/* pathLength 100: dolu kısım yüzde olarak verilir. Boşken yuvarlak uç nokta gibi görünmesin diye gizlenir. */}
      <path
        className="people"
        d={arc(PEOPLE_RADIUS, 0, 1)}
        pathLength={100}
        strokeDasharray={`${ratio * 100} 200`}
        opacity={ratio > 0 ? 1 : 0}
      />
      <text className="scene-count" x={CENTER} y="130">
        {count ?? '?'}
      </text>
      <text className="scene-capacity" x={CENTER} y="147">
        {t(`/ ${capacity} kişi`, `of ${capacity} seats`)}
      </text>
    </svg>
  )
}
