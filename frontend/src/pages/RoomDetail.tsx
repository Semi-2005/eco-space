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

const POLL_MS = 10_000

const loadDetails = (signal: AbortSignal) =>
  Promise.all([getUpcomingLessons(signal), getPrecoolPlans(signal), getOpenTasks(signal)])

function Lessons({ lessons, now }: { lessons: Lesson[]; now: number }) {
  if (lessons.length === 0) return <p className="muted-text">Önümüzdeki 24 saatte ders yok.</p>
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
            <span className="hint">{lesson.expected_count} kişi bekleniyor</span>
          </span>
          {lesson.cancelled ? (
            <span className="badge">İptal</span>
          ) : Date.parse(lesson.starts_at) <= now ? (
            <span className="badge strong">Şu an</span>
          ) : (
            lesson.is_exam && <span className="badge">Sınav</span>
          )}
        </li>
      ))}
    </ul>
  )
}

function planText(plan: PrecoolPlan | undefined, now: number) {
  if (!plan) return 'Sıradaki ders olmadığı için klima önceden açılmayacak.'
  const target = `${formatNumber(plan.target_c)} °C, kademe ${plan.tier}`
  if (plan.active) return `Klima ${formatClock(plan.starts_at)} dersi için açıldı (${target}).`
  if (Date.parse(plan.starts_at) <= now) return 'Ders başladı, hazırlık bitti.'
  const opensAt = plan.precool_starts_at
  const day = formatDate(opensAt) === formatDate(new Date(now)) ? 'bugün' : formatDate(opensAt)
  return `Klima açılışı ${day} ${formatClock(opensAt)}, dersten ${formatNumber(plan.minutes, 0)} dk önce. Hedef ${target}.`
}

function StaffTask({ task }: { task: Task | undefined }) {
  if (!task) return <p className="muted-text">Açık görev yok. Sınıf boş kalınca görevliye Telegram'dan görev gider.</p>
  return (
    <p>
      {task.message}
      <span className="hint">Görev {formatMoment(task.created_at)} itibarıyla açık, görevlinin yapması bekleniyor.</span>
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
      <PageShell title="Sınıf bulunamadı" description={`"${roomId}" koduyla kayıtlı sınıf yok.`}>
        <Link to="/">Sınıflara dön</Link>
      </PageShell>
    )
  }

  const [lessons, plans, tasks] = data ?? [[], [], []]
  const ofRoom = (item: { room_id: string }) => item.room_id === roomId

  return (
    <PageShell title={`Sınıf ${room?.name ?? roomId}`} description="Anlık durum ve önümüzdeki 24 saat.">
      {(failed || detailsFailed) && (
        <p className="alert" role="alert">
          Sunucuya ulaşılamıyor, yeniden deneniyor.{room && ' Aşağıdaki bilgiler güncel olmayabilir.'}
        </p>
      )}
      {!room && !failed && <div className="placeholder">Yükleniyor…</div>}
      {room && (
        <div className="room-detail">
          <div>
            <RoomCard room={room} />
            <p className="after-form">
              <Link to={`/kamera?sinif=${encodeURIComponent(room.id)}`}>Bu sınıfı telefonla say</Link>
            </p>
          </div>
          {data && (
            <div>
              <section className="panel">
                <h2>Dersler</h2>
                <Lessons lessons={lessons.filter(ofRoom)} now={loadedAt} />
              </section>
              <section className="panel">
                <h2>{room.has_iot ? 'Derse hazırlık' : 'Görevli görevi'}</h2>
                {room.has_iot ? <p>{planText(plans.find(ofRoom), loadedAt)}</p> : <StaffTask task={tasks.find(ofRoom)} />}
              </section>
            </div>
          )}
        </div>
      )}
    </PageShell>
  )
}
