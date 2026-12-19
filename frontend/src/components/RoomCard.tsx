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
 * karanlık. Işığın durumu ayrıca yazıyla da yazar.
 */
export default function RoomCard({ room }: { room: Room }) {
  const { count, capacity, light, ac } = room
  const known = count !== null
  const lighting = light ? (light.on ? 'lit' : 'dark') : ''

  return (
    <article className={`room ${lighting}`}>
      <header className="card-head">
        <h2>
          <Link to={`/siniflar/${encodeURIComponent(room.id)}`}>{room.name}</Link>
        </h2>
        {!room.has_iot && <span className="badge">IoT yok</span>}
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
