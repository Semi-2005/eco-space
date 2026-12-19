import { Link } from 'react-router'
import type { Room } from '../api/client'
import { formatMoment, formatNumber } from '../format'
import LightSwitch from './LightSwitch'

function acText(ac: NonNullable<Room['ac']>) {
  if (!ac.on) return 'Kapalı'
  const details = [
    ac.target_c != null && `${formatNumber(ac.target_c)} °C`,
    ac.tier != null && `kademe ${ac.tier}`,
  ].filter(Boolean)
  return details.length > 0 ? details.join(', ') : 'Açık'
}

type Air = 'heating' | 'cooling'

const AC_MODES: Record<NonNullable<Room['ac_mode']>, { air: Air; label: string }> = {
  ısıtma: { air: 'heating', label: 'Isıtıyor' },
  soğutma: { air: 'cooling', label: 'Soğutuyor' },
}

function AirIcon({ air }: { air: Air }) {
  return (
    <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {air === 'heating' ? (
        <path d="M12 3c.5 3.5 5 5.5 5 10.5a5 5 0 0 1-10 0c0-1.8.8-3 1.8-4 .3 1.5 1 2.3 1.9 2.5C10.5 9 10.5 6 12 3Z" />
      ) : (
        <path d="M12 2v20M3.3 7l17.4 10M20.7 7 3.3 17M9 4l3 3 3-3M9 20l3-3 3 3M3.5 11l4-1-1-4M20.5 13l-4 1 1 4M3.5 13l4 1-1 4M20.5 11l-4-1 1-4" />
      )}
    </svg>
  )
}

function StatusRow({ label, on, text }: { label: string; on?: boolean; text: string }) {
  return (
    <div className="device">
      <dt>{label}</dt>
      <dd className={on ? 'on' : undefined}>{text}</dd>
    </div>
  )
}

/**
 * Sınıfın kendisi gibi görünür: ışık açıkken aydınlık ve tavan lambası yanık, kapalıyken
 * karanlık. Çalışan klima havasını da gösterir: ısıtırken yükselen sıcak, soğuturken inen soğuk dalga.
 * Hepsi yazıyla da yazar.
 */
export default function RoomCard({ room }: { room: Room }) {
  const { count, capacity, light, ac } = room
  const known = count !== null
  const lighting = light ? (light.on ? 'lit' : 'dark') : ''
  const mode = room.ac_mode && AC_MODES[room.ac_mode]

  return (
    <article className={`room ${lighting} ${mode ? mode.air : ''}`}>
      {mode && <span className="air" aria-hidden="true" />}
      <header className="card-head">
        <h2>
          <Link to={`/siniflar/${encodeURIComponent(room.id)}`}>{room.name}</Link>
        </h2>
        {!room.has_iot && <span className="badge">IoT yok</span>}
        {mode && (
          <span className="air-badge">
            <AirIcon air={mode.air} />
            {mode.label}
          </span>
        )}
      </header>

      <p className="count">
        {known ? (
          <>
            <strong>{count}</strong> / {capacity} kişi
          </>
        ) : (
          <>
            <strong className="unknown">Bilinmiyor</strong> {capacity} kişilik
          </>
        )}
      </p>
      <div className="bar" aria-hidden="true">
        <span style={{ width: `${known && capacity > 0 ? Math.min(100, (count / capacity) * 100) : 0}%` }} />
      </div>
      <p className="muted-text">{room.count_ts ? `Son sayım ${formatMoment(room.count_ts)}` : 'Henüz sayım gelmedi'}</p>

      {room.has_iot ? (
        <dl className="devices">
          {light ? <LightSwitch room={room} on={light.on} /> : <StatusRow label="Işık" text="Bilgi yok" />}
          <StatusRow label="Klima" on={ac?.on} text={ac ? acText(ac) : 'Bilgi yok'} />
        </dl>
      ) : (
        <p className="devices muted-text">Işığı ve klimayı görevli kapatır.</p>
      )}
    </article>
  )
}
