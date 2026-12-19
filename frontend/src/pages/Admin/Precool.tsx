import { getPrecoolPlans, type PrecoolPlan } from '../../api/client'
import PageShell from '../../components/PageShell'
import SettingsForm from '../../components/SettingsForm'
import { formatClock, formatDate, formatNumber } from '../../format'
import { usePolling } from '../../hooks/usePolling'
import { t } from '../../i18n'

const POLL_MS = 10_000

const GROUPS = [
  {
    legend: t('Süre', 'Time'),
    note: t('Süre = temel + sıcaklık eki + doluluk eki. Üst sınırla kesilir, sınavda çarpanla uzar.', 'Time = base + temperature extra + occupancy extra. It is capped at the upper limit and multiplied for exams.'),
    fields: [
      { key: 'precool_base_min', label: t('Temel süre', 'Base time'), unit: t('dakika', 'minutes') },
      { key: 'precool_occupancy_max_min', label: t('Doluluk eki (tam dolu sınıf)', 'Occupancy extra (full room)'), unit: t('dakika', 'minutes') },
      { key: 'precool_max_min', label: t('Üst sınır', 'Upper limit'), unit: t('dakika', 'minutes') },
      { key: 'precool_exam_multiplier', label: t('Sınav çarpanı', 'Exam multiplier'), unit: t('kat', 'times') },
    ],
  },
  {
    legend: t('Dış sıcaklık', 'Outside temperature'),
    fields: [
      { key: 'precool_hot_above_c', label: t('Soğutma eşiği', 'Cooling threshold'), unit: '°C' },
      { key: 'precool_cold_below_c', label: t('Isıtma eşiği', 'Heating threshold'), unit: '°C' },
      { key: 'precool_temp_step_c', label: t('Kademe genişliği', 'Step size'), unit: '°C' },
      { key: 'precool_temp_step_min', label: t('Kademe başına ek süre', 'Extra time per step'), unit: t('dakika', 'minutes') },
      { key: 'weather_override_c', label: t('Elle dış sıcaklık (demo)', 'Manual outside temperature (demo)'), unit: '°C', optional: true },
    ],
  },
]

function breakdown(plan: PrecoolPlan) {
  const parts = [t(`${formatNumber(plan.base_min)} temel`, `${formatNumber(plan.base_min)} base`)]
  if (plan.temp_extra_min > 0) parts.push(`${formatNumber(plan.temp_extra_min)} ${t(plan.mode, plan.mode === 'ısıtma' ? 'heating' : 'cooling')}`)
  if (plan.occupancy_extra_min > 0) parts.push(t(`${formatNumber(plan.occupancy_extra_min)} doluluk`, `${formatNumber(plan.occupancy_extra_min)} occupancy`))
  let text = parts.join(' + ')
  if (plan.capped) text += t(', üst sınırda', ', at the upper limit')
  if (plan.exam_multiplier !== 1) text += t(`, sınav ×${formatNumber(plan.exam_multiplier, 2)}`, `, exam ×${formatNumber(plan.exam_multiplier, 2)}`)
  return text
}

function outside(plan: PrecoolPlan) {
  if (plan.outside_c === null) return t('Bilinmiyor', 'Unknown')
  return (
    <>
      {formatNumber(plan.outside_c)} °C
      <div className="hint">{plan.outside_source === 'elle' ? t('elle girildi', 'entered by hand') : t('tahmin', 'forecast')}</div>
    </>
  )
}

function statusText(plan: PrecoolPlan, now: number) {
  if (plan.active) return t('Hazırlanıyor', 'Preparing')
  return Date.parse(plan.starts_at) <= now ? t('Ders sürüyor', 'In progress') : t('Bekliyor', 'Waiting')
}

function Plans({ plans, now }: { plans: PrecoolPlan[]; now: number }) {
  if (plans.length === 0) return <p className="muted-text">{t("IoT'li sınıflarda sıradaki ders yok.", 'No upcoming lessons in rooms with IoT.')}</p>
  return (
    <table className="table">
      <thead>
        <tr>
          <th scope="col">{t('Sınıf', 'Room')}</th>
          <th scope="col">{t('Ders', 'Lesson')}</th>
          <th scope="col">{t('Başlangıç', 'Start')}</th>
          <th scope="col">{t('Klima açılışı', 'AC starts')}</th>
          <th scope="col">{t('Süre', 'Time')}</th>
          <th scope="col">{t('Dış sıcaklık', 'Outside')}</th>
          <th scope="col">{t('Klima', 'AC')}</th>
          <th scope="col">{t('Durum', 'Status')}</th>
        </tr>
      </thead>
      <tbody>
        {plans.map((plan) => (
          <tr key={plan.lesson_id}>
            <th scope="row">{plan.room_id}</th>
            <td>
              {plan.title} {plan.is_exam && <span className="badge">{t('Sınav', 'Exam')}</span>}
              <div className="hint">{t(`${plan.expected_count} kişi bekleniyor`, `${plan.expected_count} people expected`)}</div>
            </td>
            <td>
              {formatClock(plan.starts_at)}
              <div className="hint">{formatDate(plan.starts_at)}</div>
            </td>
            <td>
              <strong>{formatClock(plan.precool_starts_at)}</strong>
            </td>
            <td>
              {formatNumber(plan.minutes)} {t('dk', 'min')}
              <div className="hint">{breakdown(plan)}</div>
            </td>
            <td>{outside(plan)}</td>
            <td>
              {formatNumber(plan.target_c)} °C
              <div className="hint">{t('kademe', 'level')} {plan.tier}</div>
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
    <PageShell title={t('Ön soğutma', 'Pre-cooling')} description={t('Sınıf, ders başlamadan önce hedef sıcaklığa getirilir. Soğuk havada aynı hesap ısıtma için çalışır.', 'The room is brought to the target temperature before the lesson starts. In cold weather the same calculation is used for heating.')}>
      <section className="panel table-wrap">
        <h2>{t('Sıradaki dersler için plan', 'Plan for upcoming lessons')}</h2>
        {failed && (
          <p className="error-text" role="alert">
            {t('Plan yenilenemedi, yeniden deneniyor.', 'The plan could not be refreshed, retrying.')}
          </p>
        )}
        {!plans && !failed && <p className="muted-text">{t('Yükleniyor…', 'Loading…')}</p>}
        {plans && <Plans plans={plans} now={loadedAt} />}
      </section>
      <SettingsForm groups={GROUPS} onSaved={reload} />
    </PageShell>
  )
}
