import { Link, useParams } from 'react-router'
import {
  getOpenTasks,
  getPrecoolPlans,
  getUpcomingLessons,
  type Lesson,
  type PrecoolPlan,
  type Task,
} from '../api/client'
import PageShell from '../components/PageShell'
import RoomCard from '../components/RoomCard'
import { formatClock, formatDate, formatMoment, formatNumber } from '../format'
import { usePolling } from '../hooks/usePolling'
import { useRooms } from '../hooks/useRooms'
import { taskMessage } from '../i18n-server'
import { t } from '../i18n'

const POLL_MS = 10_000

const loadDetails = (signal: AbortSignal) =>
  Promise.all([getUpcomingLessons(signal), getPrecoolPlans(signal), getOpenTasks(signal)])

function Lessons({ lessons, now }: { lessons: Lesson[]; now: number }) {
  if (lessons.length === 0) return <p className="muted-text">{t('Önümüzdeki 24 saatte ders yok.', 'No lessons in the next 24 hours.', 'Önümüzdeki 24 saatte toplantı yok.', 'No meetings in the next 24 hours.')}</p>
  return (
    <ul className="lessons">
      {lessons.map((lesson) => (
        <li key={lesson.id} className={lesson.cancelled ? 'cancelled' : undefined}>
          <span className="lesson-time">
            {formatClock(lesson.starts_at)}–{formatClock(lesson.ends_at)}
            <span className="hint">{formatDate(lesson.starts_at)}</span>
          </span>
          <span>
            <span className="lesson-title">{lesson.title}</span>
            <span className="hint">{t(`${lesson.expected_count} kişi bekleniyor`, `${lesson.expected_count} people expected`)}</span>
          </span>
          {lesson.cancelled ? (
            <span className="badge">{t('İptal', 'Cancelled')}</span>
          ) : Date.parse(lesson.starts_at) <= now ? (
            <span className="badge strong">{t('Şu an', 'Now')}</span>
          ) : (
            lesson.is_exam && <span className="badge">{t('Sınav', 'Exam', 'Önemli', 'Key')}</span>
          )}
        </li>
      ))}
    </ul>
  )
}

function planText(plan: PrecoolPlan | undefined, now: number) {
  if (!plan) return t('Sıradaki ders olmadığı için klima önceden açılmayacak.', 'There is no upcoming lesson, so the AC will not start early.', 'Sıradaki toplantı olmadığı için klima önceden açılmayacak.', 'There is no upcoming meeting, so the AC will not start early.')
  const target = t(`${formatNumber(plan.target_c)} °C, kademe ${plan.tier}`, `${formatNumber(plan.target_c)} °C, level ${plan.tier}`)
  if (plan.active) return t(`Klima ${formatClock(plan.starts_at)} dersi için açıldı (${target}).`, `The AC is on for the ${formatClock(plan.starts_at)} lesson (${target}).`, `Klima ${formatClock(plan.starts_at)} toplantısı için açıldı (${target}).`, `The AC is on for the ${formatClock(plan.starts_at)} meeting (${target}).`)
  if (Date.parse(plan.starts_at) <= now) return t('Ders başladı, hazırlık bitti.', 'The lesson has started, preparation is done.', 'Toplantı başladı, hazırlık bitti.', 'The meeting has started, preparation is done.')
  const opensAt = plan.precool_starts_at
  const day = formatDate(opensAt) === formatDate(new Date(now)) ? t('bugün', 'today') : formatDate(opensAt)
  return t(`Klima açılışı ${day} ${formatClock(opensAt)}, dersten ${formatNumber(plan.minutes, 0)} dk önce. Hedef ${target}.`, `The AC starts ${day} at ${formatClock(opensAt)}, ${formatNumber(plan.minutes, 0)} min before the lesson. Target ${target}.`, `Klima açılışı ${day} ${formatClock(opensAt)}, toplantıdan ${formatNumber(plan.minutes, 0)} dk önce. Hedef ${target}.`, `The AC starts ${day} at ${formatClock(opensAt)}, ${formatNumber(plan.minutes, 0)} min before the meeting. Target ${target}.`)
}

function StaffTask({ task }: { task: Task | undefined }) {
  if (!task) return <p className="muted-text">{t("Açık görev yok. Sınıf boş kalınca görevliye Telegram'dan görev gider.", 'No open task. When the room stays empty, staff get a task on Telegram.', "Açık görev yok. Oda boş kalınca görevliye Telegram'dan görev gider.")}</p>
  return (
    <p>
      {taskMessage(task)}
      <span className="hint">{t(
          `Görev ${formatMoment(task.created_at)} itibarıyla açık, görevlinin yapması bekleniyor.`,
          `Task open since ${formatMoment(task.created_at)}, waiting for staff.`,
        )}</span>
    </p>
  )
}

export default function RoomDetail() {
  const { roomId = '' } = useParams()
  const { rooms, failed } = useRooms()
  const { data, failed: detailsFailed, loadedAt } = usePolling(loadDetails, POLL_MS)
  const room = rooms?.find((item) => item.id === roomId)

  if (rooms && !room) {
    return (
      <PageShell title={t('Sınıf bulunamadı', 'Room not found', 'Oda bulunamadı')} description={t(`"${roomId}" koduyla kayıtlı sınıf yok.`, `There is no room with the code "${roomId}".`, `"${roomId}" koduyla kayıtlı oda yok.`)}>
        <Link to="/">{t('Sınıflara dön', 'Back to rooms', 'Odalara dön')}</Link>
      </PageShell>
    )
  }

  const [lessons, plans, tasks] = data ?? [[], [], []]
  const ofRoom = (item: { room_id: string }) => item.room_id === roomId

  return (
    <PageShell title={t(`Sınıf ${room?.name ?? roomId}`, `Room ${room?.name ?? roomId}`, `Oda ${room?.name ?? roomId}`)} description={t('Anlık durum ve önümüzdeki 24 saat.', 'Current status and the next 24 hours.')}>
      {(failed || detailsFailed) && (
        <p className="alert" role="alert">
          {t('Sunucuya ulaşılamıyor, yeniden deneniyor.', 'The server cannot be reached, retrying.')}{room && t(' Aşağıdaki bilgiler güncel olmayabilir.', ' The information below may be out of date.')}
        </p>
      )}
      {!room && !failed && <div className="placeholder">{t('Yükleniyor…', 'Loading…')}</div>}
      {room && (
        <div className="room-detail">
          <RoomCard room={room} linked={false} />
          {data && (
            <div>
              <section className="panel">
                <h2>{t('Dersler', 'Lessons', 'Toplantılar', 'Meetings')}</h2>
                <Lessons lessons={lessons.filter(ofRoom)} now={loadedAt} />
              </section>
              <section className="panel">
                <h2>{room.has_iot ? t('Derse hazırlık', 'Preparing for the lesson', 'Toplantıya hazırlık', 'Preparing for the meeting') : t('Görevli görevi', 'Staff task')}</h2>
                {room.has_iot ? <p>{planText(plans.find(ofRoom), loadedAt)}</p> : <StaffTask task={tasks.find(ofRoom)} />}
              </section>
            </div>
          )}
        </div>
      )}
    </PageShell>
  )
}
