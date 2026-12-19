import { getDevices, getHealth, getRooms, type Device } from '../api/client'
import PageShell from '../components/PageShell'
import { formatMoment, formatNumber } from '../format'
import { usePolling } from '../hooks/usePolling'

const POLL_MS = 2000

const load = (signal: AbortSignal) => Promise.all([getDevices(signal), getRooms(signal), getHealth(signal)])

function stateText({ kind, state }: Device) {
  if (!state) return 'Bilgi yok'
  if (!state.on) return 'Kapalı'
  if (kind !== 'ac' || typeof state.target_c !== 'number') return 'Açık'
  return `Açık, ${formatNumber(state.target_c)} °C, kademe ${String(state.tier)}`
}

export default function Devices() {
  const { data, failed } = usePolling(load, POLL_MS)
  const [devices, rooms, health] = data ?? [[], [], null]
  const withIot = new Map(rooms.filter((room) => room.has_iot).map((room) => [room.id, room.name]))
  const rows = devices
    .filter((device) => withIot.has(device.room_id))
    .sort((a, b) => a.room_id.localeCompare(b.room_id, 'tr') || b.kind.localeCompare(a.kind)) // önce ışık, sonra klima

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
      {data && (
        <div className="panel table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th scope="col">Sınıf</th>
                <th scope="col">Cihaz</th>
                <th scope="col">Durum</th>
                <th scope="col">Güç</th>
                <th scope="col">Son bildirim</th>
              </tr>
            </thead>
            <tbody>
              {rows.length === 0 && (
                <tr>
                  <td colSpan={5} className="muted-text">
                    IoT'li sınıf yok.
                  </td>
                </tr>
              )}
              {rows.map((device) => (
                <tr key={device.id}>
                  <th scope="row">{withIot.get(device.room_id)}</th>
                  <td>{device.kind === 'light' ? 'Işık' : 'Klima'}</td>
                  <td className={device.state?.on ? 'on' : undefined}>{stateText(device)}</td>
                  <td>{formatNumber(device.power_w)} W</td>
                  <td>{device.state_ts ? formatMoment(device.state_ts) : 'Henüz yok'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </PageShell>
  )
}
