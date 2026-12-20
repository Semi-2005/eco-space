import { getDevices, getHealth, getRooms, type Device, type Room } from '../api/client'
import CardLink from '../components/CardLink'
import Icon from '../components/Icon'
import { AIR_CONDITIONER, BULB, FLAME, SNOWFLAKE } from '../components/icons'
import PageShell from '../components/PageShell'
import { formatMoment, formatNumber } from '../format'
import { usePolling } from '../hooks/usePolling'
import { t } from '../i18n'

const POLL_MS = 2000

const load = (signal: AbortSignal) => Promise.all([getDevices(signal), getRooms(signal), getHealth(signal)])

function stateText({ kind, state }: Device) {
  if (!state) return t('Bağlanmadı', 'Not connected')
  if (!state.on) return t('Kapalı', 'Off')
  if (kind !== 'ac' || typeof state.target_c !== 'number') return t('Açık', 'On')
  return t(`${formatNumber(state.target_c)} °C, kademe ${String(state.tier)}`, `${formatNumber(state.target_c)} °C, level ${String(state.tier)}`)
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
      <strong>{device.kind === 'light' ? t('Işık', 'Light') : t('Klima', 'AC')}</strong>
      <span className="device-state">{stateText(device)}</span>
      <span className="hint">
        {formatNumber(device.power_w)} W, {device.state_ts ? t(`son bildirim ${formatMoment(device.state_ts)}`, `last report ${formatMoment(device.state_ts)}`) : t('henüz bildirim yok', 'no report yet')}
      </span>
    </li>
  )
}

function RoomDevices({ rooms, devices }: { rooms: Room[]; devices: Device[] }) {
  if (rooms.length === 0) return <div className="placeholder">{t("IoT'li sınıf yok.", 'No rooms with IoT.', "IoT'li oda yok.")}</div>
  return (
    <ul className="cards device-cards">
      {rooms.map((room) => (
        <li key={room.id} className="card clickable">
          <h2>
            <CardLink to={`/siniflar/${encodeURIComponent(room.id)}`}>{room.name}</CardLink>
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
      title={t('Cihazlar', 'Devices')}
      description={t("IoT'li sınıfların ışık ve klimaları. Prototipte cihazlar simüle edilir; mesajlar gerçek MQTT ile gider.", 'Lights and ACs of rooms with IoT. Devices are simulated in the prototype; messages travel over real MQTT.', "IoT'li odaların ışık ve klimaları. Prototipte cihazlar simüle edilir; mesajlar gerçek MQTT ile gider.")}
    >
      {failed && (
        <p className="alert" role="alert">
          {t('Sunucuya ulaşılamıyor, yeniden deneniyor.', 'The server cannot be reached, retrying.')}{data && t(' Aşağıdaki bilgiler güncel olmayabilir.', ' The information below may be out of date.')}
        </p>
      )}
      {!failed && health && !health.mqtt && (
        <p className="alert" role="alert">
          {t('Cihaz bağlantısı (MQTT) kopuk, yeniden deneniyor. Durumlar güncel olmayabilir, komutlar iletilmez.', 'The device connection (MQTT) is down, retrying. States may be out of date and commands are not delivered.')}
        </p>
      )}
      {!data && !failed && <div className="placeholder">{t('Yükleniyor…', 'Loading…')}</div>}
      {data && managed.length > 0 && (
        <p className="device-summary">
          {t(
            <>
              {managed.length} cihazın <strong>{running.length}</strong> tanesi açık, açık olanların toplam gücü{' '}
              <strong>{formatNumber(power)} W</strong>.
            </>,
            <>
              <strong>{running.length}</strong> of {managed.length} devices are on, with a total power of{' '}
              <strong>{formatNumber(power)} W</strong>.
            </>,
          )}
        </p>
      )}
      {data && <RoomDevices rooms={withIot} devices={managed} />}
    </PageShell>
  )
}
