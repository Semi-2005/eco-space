import { getPrecoolPlans, type PrecoolPlan } from '../../api/client'
import PageShell from '../../components/PageShell'
import SettingsForm from '../../components/SettingsForm'
import { formatClock, formatDate, formatNumber } from '../../format'
import { usePolling } from '../../hooks/usePolling'

const POLL_MS = 10_000

const GROUPS = [
  {
    legend: 'Süre',
    note: 'Süre = temel + sıcaklık eki + doluluk eki. Üst sınırla kesilir, sınavda çarpanla uzar.',
    fields: [
      { key: 'precool_base_min', label: 'Temel süre', unit: 'dakika' },
      { key: 'precool_occupancy_max_min', label: 'Doluluk eki (tam dolu sınıf)', unit: 'dakika' },
      { key: 'precool_max_min', label: 'Üst sınır', unit: 'dakika' },
      { key: 'precool_exam_multiplier', label: 'Sınav çarpanı', unit: 'kat' },
    ],
  },
  {
    legend: 'Dış sıcaklık',
    fields: [
      { key: 'precool_hot_above_c', label: 'Soğutma eşiği', unit: '°C' },
      { key: 'precool_cold_below_c', label: 'Isıtma eşiği', unit: '°C' },
      { key: 'precool_temp_step_c', label: 'Kademe genişliği', unit: '°C' },
      { key: 'precool_temp_step_min', label: 'Kademe başına ek süre', unit: 'dakika' },
      { key: 'weather_override_c', label: 'Elle dış sıcaklık (demo)', unit: '°C', optional: true },
    ],
  },
]

function breakdown(plan: PrecoolPlan) {
  const parts = [`${formatNumber(plan.base_min)} temel`]
  if (plan.temp_extra_min > 0) parts.push(`${formatNumber(plan.temp_extra_min)} ${plan.mode}`)
  if (plan.occupancy_extra_min > 0) parts.push(`${formatNumber(plan.occupancy_extra_min)} doluluk`)
  let text = parts.join(' + ')
  if (plan.capped) text += ', üst sınırda'
  if (plan.exam_multiplier !== 1) text += `, sınav ×${formatNumber(plan.exam_multiplier, 2)}`
  return text
}

function outside(plan: PrecoolPlan) {
  if (plan.outside_c === null) return 'Bilinmiyor'
  return (
    <>
      {formatNumber(plan.outside_c)} °C
      <div className="hint">{plan.outside_source === 'elle' ? 'elle girildi' : 'tahmin'}</div>
    </>
  )
}

function statusText(plan: PrecoolPlan, now: number) {
  if (plan.active) return 'Hazırlanıyor'
  return Date.parse(plan.starts_at) <= now ? 'Ders sürüyor' : 'Bekliyor'
}

function Plans({ plans, now }: { plans: PrecoolPlan[]; now: number }) {
  if (plans.length === 0) return <p className="muted-text">IoT'li sınıflarda sıradaki ders yok.</p>
  return (
    <table className="table">
      <thead>
        <tr>
          <th scope="col">Sınıf</th>
          <th scope="col">Ders</th>
          <th scope="col">Başlangıç</th>
          <th scope="col">Klima açılışı</th>
          <th scope="col">Süre</th>
          <th scope="col">Dış sıcaklık</th>
          <th scope="col">Klima</th>
          <th scope="col">Durum</th>
        </tr>
      </thead>
      <tbody>
        {plans.map((plan) => (
          <tr key={plan.lesson_id}>
            <th scope="row">{plan.room_id}</th>
            <td>
              {plan.title} {plan.is_exam && <span className="badge">Sınav</span>}
              <div className="hint">{plan.expected_count} kişi bekleniyor</div>
            </td>
            <td>
              {formatClock(plan.starts_at)}
              <div className="hint">{formatDate(plan.starts_at)}</div>
            </td>
            <td>
              <strong>{formatClock(plan.precool_starts_at)}</strong>
            </td>
            <td>
              {formatNumber(plan.minutes)} dk
              <div className="hint">{breakdown(plan)}</div>
            </td>
            <td>{outside(plan)}</td>
            <td>
              {formatNumber(plan.target_c)} °C
              <div className="hint">kademe {plan.tier}</div>
            </td>
            <td>{statusText(plan, now)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

export default function AdminPrecool() {
  const { data: plans, failed, loadedAt, reload } = usePolling(getPrecoolPlans, POLL_MS)

  return (
    <PageShell title="Ön soğutma" description="Sınıf, ders başlamadan önce hedef sıcaklığa getirilir. Soğuk havada aynı hesap ısıtma için çalışır.">
      <section className="panel table-wrap">
        <h2>Sıradaki dersler için plan</h2>
        {failed && (
          <p className="error-text" role="alert">
            Plan yenilenemedi, yeniden deneniyor.
          </p>
        )}
        {!plans && !failed && <p className="muted-text">Yükleniyor…</p>}
        {plans && <Plans plans={plans} now={loadedAt} />}
      </section>
      <SettingsForm groups={GROUPS} onSaved={reload} />
    </PageShell>
  )
}
