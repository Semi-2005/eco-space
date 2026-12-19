import { useCallback, useState } from 'react'
import { Link } from 'react-router'
import { getDevicePowers, getEnergy, type Device, type Energy as EnergyData } from '../api/client'
import PageShell from '../components/PageShell'
import { formatDuration, formatNumber, istanbulToday, istanbulToUtc } from '../format'
import { usePolling } from '../hooks/usePolling'

const POLL_MS = 10_000
const DAY_MS = 24 * 60 * 60 * 1000

/** `back`: aralığın başladığı gün, bugünden kaç gün önce. */
const PERIODS = [
  { back: 0, label: 'Bugün' },
  { back: 6, label: 'Son 7 gün' },
  { back: 29, label: 'Son 30 gün' },
]

// Küçük değerler (demoda birkaç dakika) sıfıra yuvarlanıp kaybolmasın.
const amount = (value: number) => formatNumber(value, value < 1 ? 3 : 1)
const money = (value: number) => value.toLocaleString('tr-TR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const hours = (value: number) => formatDuration(value * 60)

function Tile({ label, value, unit }: { label: string; value: string; unit: string }) {
  return (
    <div className="card tile">
      <dt>{label}</dt>
      <dd>
        <strong>{value}</strong> {unit}
      </dd>
    </div>
  )
}

function Assumptions({ energy, devices }: { energy: EnergyData; devices: Device[] }) {
  const { assumptions, rooms } = energy
  const power = (roomId: string, kind: string) => {
    const device = devices.find((d) => d.room_id === roomId && d.kind === kind)
    return device ? `${formatNumber(device.power_w)} W` : '–'
  }

  return (
    <section className="panel">
      <h2>Hesapta kullanılan varsayımlar</h2>
      <p>{assumptions.text}</p>
      <dl className="facts">
        <div>
          <dt>Elektrik birim fiyatı</dt>
          <dd>{formatNumber(assumptions.price_tl_per_kwh, 4)} TL/kWh</dd>
        </div>
        <div>
          <dt>Şebeke emisyon faktörü</dt>
          <dd>{formatNumber(assumptions.co2_kg_per_kwh, 4)} kg CO₂/kWh</dd>
        </div>
        <div>
          <dt>Sistem olmasaydı en geç kapanış</dt>
          <dd>{String(assumptions.baseline_off_hour).padStart(2, '0')}:00</dd>
        </div>
        {rooms.map((room) => (
          <div key={room.room_id}>
            <dt>{room.name} cihaz gücü</dt>
            <dd>
              Işık {power(room.room_id, 'light')} · klima {power(room.room_id, 'ac')}
            </dd>
          </div>
        ))}
      </dl>
      <p className="muted-text">
        Bu değerler <Link to="/yonetim/enerji">yönetim panelinden</Link> değiştirilir; değişiklik geçmiş günlere de uygulanır.
      </p>
    </section>
  )
}

function Report({ back }: { back: number }) {
  const load = useCallback(
    (signal: AbortSignal) => {
      const from = new Date(Date.parse(istanbulToUtc(istanbulToday(), '00:00')) - back * DAY_MS).toISOString()
      return Promise.all([getEnergy(from, signal), getDevicePowers(signal)])
    },
    [back],
  )
  const { data, failed } = usePolling(load, POLL_MS)
  const [energy, devices] = data ?? [null, []]
  const max = Math.max(0, ...(energy?.rooms.map((room) => room.kwh) ?? []))

  return (
    <>
      {failed && (
        <p className="alert" role="alert">
          Sunucuya ulaşılamıyor, yeniden deneniyor.{energy && ' Aşağıdaki bilgiler güncel olmayabilir.'}
        </p>
      )}
      {!energy && !failed && <div className="placeholder">Yükleniyor…</div>}
      {energy && (
        <>
          <dl className="cards tiles">
            <Tile label="Önlenen tüketim" value={amount(energy.total.kwh)} unit="kWh" />
            <Tile label="Tasarruf" value={money(energy.total.tl)} unit="TL" />
            <Tile label="Önlenen salım" value={amount(energy.total.co2_kg)} unit="kg CO₂" />
          </dl>

          <section className="panel table-wrap">
            <h2>Sınıflara göre</h2>
            {max === 0 && (
              <p className="muted-text">
                Bu aralıkta henüz tasarruf yok. Sistem boş bir sınıfta ışığı ya da klimayı kapatınca burada görünür.
              </p>
            )}
            <table className="table numbers">
              <thead>
                <tr>
                  <th scope="col">Sınıf</th>
                  <th scope="col" colSpan={2}>
                    Önlenen tüketim (kWh)
                  </th>
                  <th scope="col">TL</th>
                  <th scope="col">CO₂ (kg)</th>
                  <th scope="col">Işık kapalı kaldı</th>
                  <th scope="col">Klima kapalı kaldı</th>
                </tr>
              </thead>
              <tbody>
                {energy.rooms.map((room) => (
                  <tr key={room.room_id}>
                    <th scope="row">{room.name}</th>
                    <td className="bar-cell" aria-hidden="true">
                      {room.kwh > 0 && <span style={{ width: `${(room.kwh / max) * 100}%` }} />}
                    </td>
                    <td>{amount(room.kwh)}</td>
                    <td>{money(room.tl)}</td>
                    <td>{amount(room.co2_kg)}</td>
                    <td>{hours(room.light_hours)}</td>
                    <td>{hours(room.ac_hours)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          <Assumptions energy={energy} devices={devices} />
        </>
      )}
    </>
  )
}

export default function Energy() {
  const [back, setBack] = useState(0)

  return (
    <PageShell title="Enerji" description="Sistemin boş sınıflarda önlediği tüketim ve karşılığı.">
      <div className="toolbar">
        <label className="field inline-field">
          Dönem
          <select value={back} onChange={(event) => setBack(Number(event.target.value))}>
            {PERIODS.map((period) => (
              <option key={period.back} value={period.back}>
                {period.label}
              </option>
            ))}
          </select>
        </label>
      </div>
      <Report key={back} back={back} />
    </PageShell>
  )
}
