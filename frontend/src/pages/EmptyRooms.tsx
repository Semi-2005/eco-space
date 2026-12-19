import { useState } from 'react'
import { getUpcomingLessons, type Lesson, type Room } from '../api/client'
import CardLink from '../components/CardLink'
import PageShell from '../components/PageShell'
import { formatClock, formatDate, formatDuration } from '../format'
import { usePolling } from '../hooks/usePolling'
import { useRooms } from '../hooks/useRooms'
import { t } from '../i18n'

const SCHEDULE_POLL_MS = 30_000
const DURATIONS = [
  { minutes: 30, label: t('30 dakika', '30 minutes') },
  { minutes: 60, label: t('1 saat', '1 hour') },
  { minutes: 120, label: t('2 saat', '2 hours') },
  { minutes: 180, label: t('3 saat', '3 hours') },
]

type FreeRoom = { room: Room; next: Lesson | undefined; freeMin: number }

/** Dersi olmayan ve en az `needMin` dakika ders başlamayacak sınıflar, en uzun boş kalacak önce. */
function withoutLesson(rooms: Room[], lessons: Lesson[], now: number, needMin: number): FreeRoom[] {
  return rooms
    .map((room) => {
      // Liste başlangıca göre sıralı: ilki ya şu an süren ya da sıradaki derstir.
      const next = lessons.find(
        (lesson) => lesson.room_id === room.id && !lesson.cancelled && Date.parse(lesson.ends_at) > now,
      )
      return { room, next, freeMin: next ? (Date.parse(next.starts_at) - now) / 60_000 : Infinity }
    })
    .filter(({ freeMin }) => freeMin > 0 && freeMin >= needMin)
    .sort((a, b) => b.freeMin - a.freeMin || a.room.name.localeCompare(b.room.name, 'tr'))
}

function untilText({ next, freeMin }: FreeRoom, now: number) {
  if (!next || formatDate(next.starts_at) !== formatDate(new Date(now))) return t('Bugün başka dersi yok', 'No more lessons today', 'Bugün başka toplantısı yok', 'No more meetings today')
  return t(`Sıradaki ders ${formatClock(next.starts_at)}, ${formatDuration(freeMin)} var`, `Next lesson at ${formatClock(next.starts_at)}, in ${formatDuration(freeMin)}`, `Sıradaki toplantı ${formatClock(next.starts_at)}, ${formatDuration(freeMin)} var`, `Next meeting at ${formatClock(next.starts_at)}, in ${formatDuration(freeMin)}`)
}

function RoomList({ items, now }: { items: FreeRoom[]; now: number }) {
  return (
    <ul className="cards">
      {items.map((item) => (
        <li key={item.room.id} className="card clickable">
          <h3>
            <CardLink to={`/siniflar/${encodeURIComponent(item.room.id)}`}>{item.room.name}</CardLink>
          </h3>
          <p>{untilText(item, now)}</p>
          <p className="muted-text">{t(`${item.room.capacity} kişilik`, `Seats ${item.room.capacity}`)}</p>
        </li>
      ))}
    </ul>
  )
}

export default function EmptyRooms() {
  const { rooms, failed: roomsFailed, loadedAt: now } = useRooms()
  const { data: lessons, failed: lessonsFailed } = usePolling(getUpcomingLessons, SCHEDULE_POLL_MS)
  const [needMin, setNeedMin] = useState(60)

  const failed = roomsFailed || lessonsFailed
  const ready = rooms !== null && lessons !== null
  const candidates = ready ? withoutLesson(rooms, lessons, now, needMin) : []
  const empty = candidates.filter(({ room }) => room.count === 0)
  const unknown = candidates.filter(({ room }) => room.count === null)

  return (
    <PageShell title={t('Boş sınıflar', 'Free rooms', 'Boş odalar')} description={t('Şu an boş olan ve yakında dersi olmayan sınıflar.', 'Rooms that are empty now and have no lesson coming up soon.', 'Şu an boş olan ve yakında toplantısı olmayan odalar.', 'Rooms that are empty now and have no meeting coming up soon.')}>
      {failed && (
        <p className="alert" role="alert">
          {t('Sunucuya ulaşılamıyor, yeniden deneniyor.', 'The server cannot be reached, retrying.')}{ready && t(' Aşağıdaki bilgiler güncel olmayabilir.', ' The information below may be out of date.')}
        </p>
      )}
      <div className="toolbar">
        <label className="field inline-field">
          {t('En az boş süre', 'Free for at least')}
          <select value={needMin} onChange={(event) => setNeedMin(Number(event.target.value))}>
            {DURATIONS.map(({ minutes, label }) => (
              <option key={minutes} value={minutes}>
                {label}
              </option>
            ))}
          </select>
        </label>
      </div>

      {!ready && !failed && <div className="placeholder">{t('Yükleniyor…', 'Loading…')}</div>}
      {ready && empty.length === 0 && (
        <div className="placeholder">{t('Şu an bu kadar boş kalacak sınıf yok. Daha kısa bir süre seçin.', 'No room will stay free that long right now. Choose a shorter time.', 'Şu an bu kadar boş kalacak oda yok. Daha kısa bir süre seçin.')}</div>
      )}
      {empty.length > 0 && <RoomList items={empty} now={now} />}

      {unknown.length > 0 && (
        <section className="section">
          <h2>{t('Doluluğu bilinmeyenler', 'Occupancy unknown')}</h2>
          <p className="muted">{t('Dersi yok ama kişi sayısı gelmiyor; içeride biri olabilir.', 'No lesson, but no count is coming in; someone may be inside.', 'Toplantısı yok ama kişi sayısı gelmiyor; içeride biri olabilir.', 'No meeting, but no count is coming in; someone may be inside.')}</p>
          <RoomList items={unknown} now={now} />
        </section>
      )}
    </PageShell>
  )
}
