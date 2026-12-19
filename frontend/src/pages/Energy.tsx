import { useCallback, useState } from 'react'
import { Link } from 'react-router'
import { getDevices, getEnergy, type Device, type Energy as EnergyData } from '../api/client'
import PageShell from '../components/PageShell'
import { formatDuration, formatNumber, istanbulToday, istanbulToUtc } from '../format'
import { usePolling } from '../hooks/usePolling'
import { assumptionsText } from '../i18n-server'
import { locale, t } from '../i18n'

const POLL_MS = 10_000
const DAY_MS = 24 * 60 * 60 * 1000

/** `back`: aralığın başladığı gün, bugünden kaç gün önce. */
const PERIODS = [
  { back: 0, label: t('Bugün', 'Today') },
  { back: 6, label: t('Son 7 gün', 'Last 7 days') },
  { back: 29, label: t('Son 30 gün', 'Last 30 days') },
]

// Küçük değerler (demoda birkaç dakika) sıfıra yuvarlanıp kaybolmasın.
const amount = (value: number) => formatNumber(value, value < 1 ? 3 : 1)
const money = (value: number) => value.toLocaleString(locale, { minimumFractionDigits: 2, maximumFractionDigits: 2 })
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
      <h2>{t('Hesapta kullanılan varsayımlar', 'Assumptions used in the calculation')}</h2>
      <p>{assumptionsText(energy)}</p>
      <dl className="facts">
        <div>
          <dt>{t('Elektrik birim fiyatı', 'Electricity unit price')}</dt>
          <dd>{formatNumber(assumptions.price_tl_per_kwh, 4)} TL/kWh</dd>
        </div>
        <div>
          <dt>{t('Şebeke emisyon faktörü', 'Grid emission factor')}</dt>
          <dd>{formatNumber(assumptions.co2_kg_per_kwh, 4)} kg CO₂/kWh</dd>
        </div>
        <div>
          <dt>{t('Sistem olmasaydı en geç kapanış', 'Latest switch-off without the system')}</dt>
          <dd>{String(assumptions.baseline_off_hour).padStart(2, '0')}:00</dd>
        </div>
        {rooms.map((room) => (
          <div key={room.room_id}>
            <dt>{t(`${room.name} cihaz gücü`, `${room.name} device power`)}</dt>
            <dd>
              {t('Işık', 'Light')} {power(room.room_id, 'light')}, {t('klima', 'AC')} {power(room.room_id, 'ac')}
            </dd>
          </div>
        ))}
      </dl>
      <p className="muted-text">
        {t(
          <>
            Bu değerler <Link to="/yonetim/enerji">yönetim panelinden</Link> değiştirilir; değişiklik geçmiş günlere de uygulanır.
          </>,
          <>
            These values are changed in the <Link to="/yonetim/enerji">admin panel</Link>; changes also apply to past days.
          </>,
        )}
      </p>
    </section>
  )
}

function Report({ back }: { back: number }) {
  const load = useCallback(
    (signal: AbortSignal) => {
      const from = new Date(Date.parse(istanbulToUtc(istanbulToday(), '00:00')) - back * DAY_MS).toISOString()
      return Promise.all([getEnergy(from, signal), getDevices(signal)])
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
          {t('Sunucuya ulaşılamıyor, yeniden deneniyor.', 'The server cannot be reached, retrying.')}{energy && t(' Aşağıdaki bilgiler güncel olmayabilir.', ' The information below may be out of date.')}
        </p>
      )}
      {!energy && !failed && <div className="placeholder">{t('Yükleniyor…', 'Loading…')}</div>}
      {energy && (
        <>
          <dl className="cards tiles">
            <Tile label={t('Önlenen tüketim', 'Energy saved')} value={amount(energy.total.kwh)} unit="kWh" />
            <Tile label={t('Tasarruf', 'Money saved')} value={money(energy.total.tl)} unit="TL" />
            <Tile label={t('Önlenen CO₂ salımı', 'CO₂ avoided')} value={amount(energy.total.co2_kg)} unit="kg" />
          </dl>

          <section className="panel table-wrap">
            <h2>{t('Sınıflara göre', 'By room', 'Odalara göre')}</h2>
            {max === 0 && (
              <p className="muted-text">
                {t('Bu aralıkta henüz tasarruf yok. Sistem boş bir sınıfta ışığı ya da klimayı kapatınca burada görünür.', 'No savings in this period yet. They appear here when the system turns off a light or an AC in an empty room.', 'Bu aralıkta henüz tasarruf yok. Sistem boş bir odada ışığı ya da klimayı kapatınca burada görünür.')}
              </p>
            )}
            <table className="table numbers">
              <thead>
                <tr>
                  <th scope="col">{t('Sınıf', 'Room', 'Oda')}</th>
                  <th scope="col" colSpan={2}>
                    {t('Önlenen tüketim (kWh)', 'Energy saved (kWh)')}
                  </th>
                  <th scope="col">TL</th>
                  <th scope="col">CO₂ (kg)</th>
                  <th scope="col">{t('Işık kapalı kaldı', 'Light kept off')}</th>
                  <th scope="col">{t('Klima kapalı kaldı', 'AC kept off')}</th>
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
    <PageShell title={t('Enerji', 'Energy')} description={t('Sistemin boş sınıflarda önlediği tüketim ve karşılığı.', 'The energy the system saved in empty rooms, and what it is worth.', 'Sistemin boş odalarda önlediği tüketim ve karşılığı.')}>
      <div className="toolbar">
        <label className="field inline-field">
          {t('Dönem', 'Period')}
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
