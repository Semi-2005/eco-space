import { Link } from 'react-router'
import { getDevices, getHealth, getRooms, type Device, type Room } from '../api/client'
import Icon from '../components/Icon'
import { AIR_CONDITIONER, BULB, FLAME, SNOWFLAKE } from '../components/icons'
import PageShell from '../components/PageShell'
import { formatMoment, formatNumber } from '../format'
import { usePolling } from '../hooks/usePolling'

const POLL_MS = 2000

const load = (signal: AbortSignal) => Promise.all([getDevices(signal), getRooms(signal), getHealth(signal)])

function stateText({ kind, state }: Device) {
  if (!state) return 'Bilgi yok'
  if (!state.on) return 'Kapalı'
  if (kind !== 'ac' || typeof state.target_c !== 'number') return 'Açık'
  return `${formatNumber(state.target_c)} °C, kademe ${String(state.tier)}`
}

/** Açık cihazın rengi kartlardakiyle aynı: ışık sarı, ısıtan klima turuncu, soğutan mavi. */
function look({ kind, state }: Device, room: Room) {
  if (kind === 'light') return { icon: BULB, tone: state?.on ? 'light-on' : '' }
  if (!state?.on) return { icon: AIR_CONDITIONER, tone: '' }
  if (room.ac_mode === 'ısıtma') return { icon: FLAME, tone: 'heating-on' }
  if (room.ac_mode === 'soğutma') return { icon: SNOWFLAKE, tone: 'cooling-on' }
  return { icon: AIR_CONDITIONER, tone: 'ac-on' }
}

function DeviceRow({ device, room }: { device: Device; room: Room }) {
  const { icon, tone } = look(device, room)
  return (
    <li className={`device-row ${tone}`}>
      <span className="device-icon">
        <Icon size={22}>{icon}</Icon>
      </span>
      <strong>{device.kind === 'light' ? 'Işık' : 'Klima'}</strong>
      <span className="device-state">{stateText(device)}</span>
      <span className="hint">
        {formatNumber(device.power_w)} W, {device.state_ts ? `son bildirim ${formatMoment(device.state_ts)}` : 'henüz bildirim yok'}
      </span>
    </li>
  )
}

function RoomDevices({ rooms, devices }: { rooms: Room[]; devices: Device[] }) {
  if (rooms.length === 0) return <div className="placeholder">IoT'li sınıf yok.</div>
  return (
    <ul className="cards device-cards">
      {rooms.map((room) => (
        <li key={room.id} className="card">
          <h2>
            <Link to={`/siniflar/${encodeURIComponent(room.id)}`}>{room.name}</Link>
          </h2>
          <ul className="device-list">
            {devices
              .filter((device) => device.room_id === room.id)
              .sort((a, b) => b.kind.localeCompare(a.kind)) // önce ışık, sonra klima
              .map((device) => (
                <DeviceRow key={device.id} device={device} room={room} />
              ))}
          </ul>
        </li>
      ))}
    </ul>
  )
}

export default function Devices() {
  const { data, failed } = usePolling(load, POLL_MS)
  const [devices, rooms, health] = data ?? [[], [], null]
  const withIot = rooms.filter((room) => room.has_iot)
  const managed = devices.filter((device) => withIot.some((room) => room.id === device.room_id))
  const running = managed.filter((device) => device.state?.on)
  const power = running.reduce((sum, device) => sum + device.power_w, 0)

  return (
    <PageShell
      title="Cihazlar"
      description="IoT'li sınıfların ışık ve klimaları. Prototipte cihazlar simüle edilir; mesajlar gerçek MQTT ile gider."
    >
      {failed && (
        <p className="alert" role="alert">
          Sunucuya ulaşılamıyor, yeniden deneniyor.{data && ' Aşağıdaki bilgiler güncel olmayabilir.'}
        </p>
      )}
      {!failed && health && !health.mqtt && (
        <p className="alert" role="alert">
          Cihaz bağlantısı (MQTT) kopuk, yeniden deneniyor. Durumlar güncel olmayabilir, komutlar iletilmez.
        </p>
      )}
      {!data && !failed && <div className="placeholder">Yükleniyor…</div>}
      {data && managed.length > 0 && (
        <p className="device-summary">
          {managed.length} cihazın <strong>{running.length}</strong> tanesi açık, açık olanların toplam gücü{' '}
          <strong>{formatNumber(power)} W</strong>.
        </p>
      )}
      {data && <RoomDevices rooms={withIot} devices={managed} />}
    </PageShell>
  )
}
