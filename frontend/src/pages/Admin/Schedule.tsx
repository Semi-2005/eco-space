import { useEffect, useMemo, useState, type FormEvent } from 'react'
import {
  createLesson,
  deleteLesson,
  errorText,
  getRoomList,
  getSchedule,
  updateLesson,
  type Lesson,
  type LessonUpdate,
  type RoomInfo,
} from '../../api/admin'
import PageShell from '../../components/PageShell'
import { formatClock, formatDate, istanbulToday, istanbulToUtc } from '../../format'

const emptyForm = (isExam: boolean) => ({
  room_id: '',
  title: '',
  date: istanbulToday(),
  start: '09:30',
  end: '11:20',
  expected_count: '',
  is_exam: isExam,
})

/** `examsOnly`: sınav takvimi; yalnızca sınavları listeler ve ekler. */
export default function AdminSchedule({ examsOnly = false }: { examsOnly?: boolean }) {
  const noun = examsOnly ? 'Sınav' : 'Ders'

  const [lessons, setLessons] = useState<Lesson[] | null>(null)
  const [rooms, setRooms] = useState<RoomInfo[]>([])
  const [roomFilter, setRoomFilter] = useState('')
  const [showPast, setShowPast] = useState(false)
  const [form, setForm] = useState(() => emptyForm(examsOnly))
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState<number | 'new' | null>(null)

  // "Geçmiş" dersler, listenin yüklendiği ana göre ayrılır.
  const [loadedAt, setLoadedAt] = useState(0)

  const fetchAll = () => Promise.all([getSchedule(), getRoomList(), Date.now()] as const)
  const show = ([nextLessons, nextRooms, at]: Awaited<ReturnType<typeof fetchAll>>) => {
    setLessons(nextLessons)
    setRooms(nextRooms)
    setLoadedAt(at)
  }
  const load = async () => show(await fetchAll())

  useEffect(() => {
    fetchAll()
      .then(show)
      .catch((cause) => setError(errorText(cause)))
  }, [])

  const visible = useMemo(
    () =>
      (lessons ?? []).filter(
        (lesson) =>
          (!examsOnly || lesson.is_exam) &&
          (!roomFilter || lesson.room_id === roomFilter) &&
          (showPast || new Date(lesson.ends_at).getTime() >= loadedAt),
      ),
    [lessons, examsOnly, roomFilter, showPast, loadedAt],
  )

  async function run(key: number | 'new', action: () => Promise<unknown>, success: string) {
    setBusy(key)
    setError(null)
    setNotice(null)
    try {
      await action()
      await load()
      setNotice(success)
    } catch (cause) {
      setError(errorText(cause))
    } finally {
      setBusy(null)
    }
  }

  const change = (lesson: Lesson, changes: LessonUpdate, success: string) =>
    void run(lesson.id, () => updateLesson(lesson.id, changes), success)

  function remove(lesson: Lesson) {
    if (window.confirm(`"${lesson.title}" (${lesson.room_id}, ${formatDate(lesson.starts_at)}) silinsin mi? Bu geri alınamaz.`)) {
      void run(lesson.id, () => deleteLesson(lesson.id), `${noun} silindi.`)
    }
  }

  function add(event: FormEvent) {
    event.preventDefault()
    if (form.end <= form.start) {
      setError('Bitiş saati başlangıçtan sonra olmalı.')
      return
    }
    void run(
      'new',
      async () => {
        await createLesson({
          room_id: form.room_id,
          title: form.title.trim(),
          starts_at: istanbulToUtc(form.date, form.start),
          ends_at: istanbulToUtc(form.date, form.end),
          expected_count: Number(form.expected_count || 0),
          is_exam: form.is_exam,
          cancelled: false,
        })
        setForm({ ...emptyForm(examsOnly), room_id: form.room_id, date: form.date })
      },
      `"${form.title.trim()}" eklendi.`,
    )
  }

  return (
    <PageShell
      title={examsOnly ? 'Sınav takvimi' : 'Ders programı'}
      description={
        examsOnly
          ? 'Sınavlarda sınıf daha erken ve bir kademe güçlü hazırlanır. Saatler İstanbul saatiyle.'
          : 'Dersler ve sınavlar. Saatler İstanbul saatiyle.'
      }
    >
      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}
      {notice && (
        <p className="success" role="status">
          {notice}
        </p>
      )}

      <div className="toolbar">
        <label className="field inline-field">
          Sınıf
          <select value={roomFilter} onChange={(event) => setRoomFilter(event.target.value)}>
            <option value="">Tümü</option>
            {rooms.map((room) => (
              <option key={room.id} value={room.id}>
                {room.name}
              </option>
            ))}
          </select>
        </label>
        <label className="field checkbox">
          <input type="checkbox" checked={showPast} onChange={(event) => setShowPast(event.target.checked)} />
          {examsOnly ? 'Geçmiş sınavları da göster' : 'Geçmiş dersleri de göster'}
        </label>
      </div>

      {!lessons && !error && <div className="placeholder">Yükleniyor…</div>}
      {lessons && (
        <div className="panel table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th scope="col">Tarih</th>
                <th scope="col">Saat</th>
                <th scope="col">Sınıf</th>
                <th scope="col">Ders</th>
                <th scope="col">Beklenen</th>
                <th scope="col">Durum</th>
                <th scope="col">
                  <span className="visually-hidden">İşlem</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {visible.length === 0 && (
                <tr>
                  <td colSpan={7} className="muted-text">
                    {examsOnly
                      ? 'Gösterilecek sınav yok.'
                      : lessons.length === 0
                        ? 'Henüz ders eklenmemiş.'
                        : 'Bu süzgece uyan ders yok.'}
                  </td>
                </tr>
              )}
              {visible.map((lesson) => (
                <tr key={lesson.id} className={lesson.cancelled ? 'cancelled' : undefined}>
                  <td>{formatDate(lesson.starts_at)}</td>
                  <td>
                    {formatClock(lesson.starts_at)}–{formatClock(lesson.ends_at)}
                  </td>
                  <td>{lesson.room_id}</td>
                  <td>
                    {lesson.title} {lesson.is_exam && <span className="badge">Sınav</span>}
                  </td>
                  <td>{lesson.expected_count} kişi</td>
                  <td>{lesson.cancelled ? 'İptal' : 'Planlı'}</td>
                  <td className="row-actions">
                    <button
                      type="button"
                      className="button secondary inline"
                      disabled={busy !== null}
                      onClick={() =>
                        change(
                          lesson,
                          { cancelled: !lesson.cancelled },
                          lesson.cancelled ? `${noun} yeniden planlandı.` : `${noun} iptal edildi; sınıf hazırlanmayacak.`,
                        )
                      }
                    >
                      {lesson.cancelled ? 'Geri al' : 'İptal et'}
                    </button>
                    <button
                      type="button"
                      className="button secondary inline"
                      disabled={busy !== null}
                      onClick={() =>
                        change(lesson, { is_exam: !lesson.is_exam }, lesson.is_exam ? 'Derse çevrildi.' : 'Sınava çevrildi; sınıf daha erken hazırlanacak.')
                      }
                    >
                      {lesson.is_exam ? 'Derse çevir' : 'Sınava çevir'}
                    </button>
                    <button
                      type="button"
                      className="button secondary inline danger"
                      disabled={busy !== null}
                      onClick={() => remove(lesson)}
                    >
                      Sil
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <form className="panel" onSubmit={add}>
        <h2>{noun} ekle</h2>
        <div className="form-grid">
          <label className="field">
            Sınıf
            <select required value={form.room_id} onChange={(event) => setForm({ ...form, room_id: event.target.value })}>
              <option value="" disabled>
                Seçin
              </option>
              {rooms.map((room) => (
                <option key={room.id} value={room.id}>
                  {room.name}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            Ders
            <input
              required
              maxLength={128}
              placeholder="Veri Yapıları"
              value={form.title}
              onChange={(event) => setForm({ ...form, title: event.target.value })}
            />
          </label>
          <label className="field">
            Tarih
            <input type="date" required value={form.date} onChange={(event) => setForm({ ...form, date: event.target.value })} />
          </label>
          <label className="field">
            Başlangıç
            <input type="time" required value={form.start} onChange={(event) => setForm({ ...form, start: event.target.value })} />
          </label>
          <label className="field">
            Bitiş
            <input type="time" required value={form.end} onChange={(event) => setForm({ ...form, end: event.target.value })} />
          </label>
          <label className="field">
            Beklenen kişi sayısı
            <input
              type="number"
              min={0}
              step={1}
              value={form.expected_count}
              onChange={(event) => setForm({ ...form, expected_count: event.target.value })}
            />
          </label>
          {!examsOnly && (
            <label className="field checkbox">
              <input type="checkbox" checked={form.is_exam} onChange={(event) => setForm({ ...form, is_exam: event.target.checked })} />
              Sınav (daha erken ön soğutma)
            </label>
          )}
        </div>
        <button className="button inline" type="submit" disabled={busy !== null}>
          {busy === 'new' ? 'Ekleniyor…' : `${noun} ekle`}
        </button>
      </form>
    </PageShell>
  )
}
