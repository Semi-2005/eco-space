import { Link } from 'react-router'
import type { Room } from '../api/client'
import { formatNumber, formatTime } from '../format'
import LightSwitch from './LightSwitch'

function acText(ac: NonNullable<Room['ac']>) {
  if (!ac.on) return 'Kapalı'
  const parts = ['Açık']
  if (ac.tier != null) parts.push(`kademe ${ac.tier}`)
  if (ac.target_c != null) parts.push(`${formatNumber(ac.target_c)} °C`)
  return parts.join(' · ')
}

function Device({ label, on, text }: { label: string; on?: boolean; text: string }) {
  return (
    <div className="device">
      <dt>{label}</dt>
      <dd className={on ? 'on' : undefined}>{text}</dd>
    </div>
  )
}

export default function RoomCard({ room }: { room: Room }) {
  const { count, capacity, light, ac } = room
  const known = count !== null

  return (
    <article className="card">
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
      <p className="muted-text">
        {room.count_ts ? `Son sayım ${formatTime(room.count_ts)}` : 'Henüz sayım gelmedi'}
      </p>

      {room.has_iot ? (
        <>
          <dl className="devices">
            <Device label="Işık" on={light?.on} text={light ? (light.on ? 'Açık' : 'Kapalı') : 'Bilgi yok'} />
            <Device label="Klima" on={ac?.on} text={ac ? acText(ac) : 'Bilgi yok'} />
          </dl>
          {light && <LightSwitch room={room} on={light.on} />}
        </>
      ) : (
        <p className="devices muted-text">Işık ve klima elle yönetiliyor.</p>
      )}
    </article>
  )
}
