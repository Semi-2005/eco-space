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
    note: t('Süre = temel + sıcaklık eki + doluluk eki. Üst sınırla kesilir, sınavda çarpanla uzar.', 'Time = base + temperature extra + occupancy extra. It is capped at the upper limit and multiplied for exams.', 'Süre = temel + sıcaklık eki + doluluk eki. Üst sınırla kesilir, önemli toplantıda çarpanla uzar.', 'Time = base + temperature extra + occupancy extra. It is capped at the upper limit and multiplied for key meetings.'),
    fields: [
      { key: 'precool_base_min', label: t('Temel süre', 'Base time'), unit: t('dakika', 'minutes') },
      { key: 'precool_occupancy_max_min', label: t('Doluluk eki (tam dolu sınıf)', 'Occupancy extra (full room)', 'Doluluk eki (tam dolu oda)'), unit: t('dakika', 'minutes') },
      { key: 'precool_max_min', label: t('Üst sınır', 'Upper limit'), unit: t('dakika', 'minutes') },
      { key: 'precool_exam_multiplier', label: t('Sınav çarpanı', 'Exam multiplier', 'Önemli toplantı çarpanı', 'Key meeting multiplier'), unit: t('kat', 'times') },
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
  if (plan.exam_multiplier !== 1) text += t(`, sınav ×${formatNumber(plan.exam_multiplier, 2)}`, `, exam ×${formatNumber(plan.exam_multiplier, 2)}`, `, önemli ×${formatNumber(plan.exam_multiplier, 2)}`, `, key meeting ×${formatNumber(plan.exam_multiplier, 2)}`)
  return text
}

function outsideText(plan: PrecoolPlan) {
  if (plan.outside_c === null) return t('Bilinmiyor', 'Unknown')
  const source = plan.outside_source === 'elle' ? t('elle girildi', 'entered by hand') : t('tahmin', 'forecast')
  return `${formatNumber(plan.outside_c)} °C (${source})`
}

function statusText(plan: PrecoolPlan, now: number) {
  if (plan.active) return t('Hazırlanıyor', 'Preparing')
  return Date.parse(plan.starts_at) <= now ? t('Ders sürüyor', 'In progress', 'Toplantı sürüyor') : t('Bekliyor', 'Waiting')
}

/** Bir dersin hazırlığı: klima kaçta açılıyor, ders kaçta başlıyor ve aradaki süre nasıl hesaplandı. */
function PlanCard({ plan, now }: { plan: PrecoolPlan; now: number }) {
  return (
    <li className="panel plan">
      <header>
        <h3>
          {plan.room_name} <span>{plan.title}</span>
        </h3>
        {plan.is_exam && <span className="badge">{t('Sınav', 'Exam', 'Önemli', 'Key')}</span>}
        <span className={plan.active ? 'badge strong' : 'badge'}>{statusText(plan, now)}</span>
      </header>
      <div className="plan-times">
        <div>
          <span className="hint">{t('Klima açılışı', 'AC starts')}</span>
          <strong>{formatClock(plan.precool_starts_at)}</strong>
        </div>
        <span className="plan-line">{t(`${formatNumber(plan.minutes)} dk`, `${formatNumber(plan.minutes)} min`)}</span>
        <div>
          <span className="hint">{t('Ders', 'Lesson', 'Toplantı', 'Meeting')}</span>
          <strong>{formatClock(plan.starts_at)}</strong>
        </div>
      </div>
      <p className="hint">{breakdown(plan)}</p>
      <dl>
        <div>
          <dt>{t('Gün', 'Day')}</dt>
          <dd>{formatDate(plan.starts_at)}</dd>
        </div>
        <div>
          <dt>{t('Beklenen', 'Expected')}</dt>
          <dd>{t(`${plan.expected_count} kişi`, `${plan.expected_count} people`)}</dd>
        </div>
        <div>
          <dt>{t('Dış sıcaklık', 'Outside')}</dt>
          <dd>{outsideText(plan)}</dd>
        </div>
        <div>
          <dt>{t('Klima', 'AC')}</dt>
          <dd>{t(`${formatNumber(plan.target_c)} °C, kademe ${plan.tier}`, `${formatNumber(plan.target_c)} °C, level ${plan.tier}`)}</dd>
        </div>
      </dl>
    </li>
  )
}

function Plans({ plans, now }: { plans: PrecoolPlan[]; now: number }) {
  if (plans.length === 0) return <p className="muted-text">{t("IoT'li sınıflarda sıradaki ders yok.", 'No upcoming lessons in rooms with IoT.', "IoT'li odalarda sıradaki toplantı yok.", 'No upcoming meetings in rooms with IoT.')}</p>
  return (
    <ul className="plans">
      {plans.map((plan) => (
        <PlanCard key={plan.lesson_id} plan={plan} now={now} />
      ))}
    </ul>
  )
}

export default function AdminPrecool() {
  const { data: plans, failed, loadedAt, reload } = usePolling(getPrecoolPlans, POLL_MS)

  return (
    <PageShell title={t('Ön soğutma', 'Pre-cooling')} description={t('Sınıf, ders başlamadan önce hedef sıcaklığa getirilir. Soğuk havada aynı hesap ısıtma için çalışır.', 'The room is brought to the target temperature before the lesson starts. In cold weather the same calculation is used for heating.', 'Oda, toplantı başlamadan önce hedef sıcaklığa getirilir. Soğuk havada aynı hesap ısıtma için çalışır.', 'The room is brought to the target temperature before the meeting starts. In cold weather the same calculation is used for heating.')}>
      <section className="plans-section">
        <h2>{t('Sıradaki dersler için plan', 'Plan for upcoming lessons', 'Sıradaki toplantılar için plan', 'Plan for upcoming meetings')}</h2>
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
