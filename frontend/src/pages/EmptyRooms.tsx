import { useState } from 'react'
import { getUpcomingLessons, type Lesson, type Room } from '../api/client'
import PageShell from '../components/PageShell'
import { formatClock, formatDate, formatDuration } from '../format'
import { usePolling } from '../hooks/usePolling'
import { useRooms } from '../hooks/useRooms'

const SCHEDULE_POLL_MS = 30_000
const DURATIONS = [
  { minutes: 30, label: '30 dakika' },
  { minutes: 60, label: '1 saat' },
  { minutes: 120, label: '2 saat' },
  { minutes: 180, label: '3 saat' },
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
  if (!next || formatDate(next.starts_at) !== formatDate(new Date(now))) return 'Bugün başka dersi yok'
  return `Sıradaki ders ${formatClock(next.starts_at)}, ${formatDuration(freeMin)} var`
}

function RoomList({ items, now }: { items: FreeRoom[]; now: number }) {
  return (
    <ul className="cards">
      {items.map((item) => (
        <li key={item.room.id} className="card">
          <h3>{item.room.name}</h3>
          <p>{untilText(item, now)}</p>
          <p className="muted-text">{item.room.capacity} kişilik</p>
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
    <PageShell title="Boş sınıflar" description="Şu an boş olan ve yakında dersi olmayan sınıflar.">
      {failed && (
        <p className="alert" role="alert">
          Sunucuya ulaşılamıyor, yeniden deneniyor.{ready && ' Aşağıdaki bilgiler güncel olmayabilir.'}
        </p>
      )}
      <div className="toolbar">
        <label className="field inline-field">
          En az boş süre
          <select value={needMin} onChange={(event) => setNeedMin(Number(event.target.value))}>
            {DURATIONS.map(({ minutes, label }) => (
              <option key={minutes} value={minutes}>
                {label}
              </option>
            ))}
          </select>
        </label>
      </div>

      {!ready && !failed && <div className="placeholder">Yükleniyor…</div>}
      {ready && empty.length === 0 && (
        <div className="placeholder">Şu an bu kadar boş kalacak sınıf yok. Daha kısa bir süre seçin.</div>
      )}
      {empty.length > 0 && <RoomList items={empty} now={now} />}

      {unknown.length > 0 && (
        <section className="section">
          <h2>Doluluğu bilinmeyenler</h2>
          <p className="muted">Dersi yok ama kişi sayısı gelmiyor; içeride biri olabilir.</p>
          <RoomList items={unknown} now={now} />
        </section>
      )}
    </PageShell>
  )
}
