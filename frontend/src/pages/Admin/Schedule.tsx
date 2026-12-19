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
import { t } from '../../i18n'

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
  const noun = examsOnly ? t('Sınav', 'Exam') : t('Ders', 'Lesson')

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
    if (window.confirm(t(`"${lesson.title}" (${lesson.room_id}, ${formatDate(lesson.starts_at)}) silinsin mi? Bu geri alınamaz.`, `Delete "${lesson.title}" (${lesson.room_id}, ${formatDate(lesson.starts_at)})? This cannot be undone.`))) {
      void run(lesson.id, () => deleteLesson(lesson.id), t(`${noun} silindi.`, `${noun} deleted.`))
    }
  }

  function add(event: FormEvent) {
    event.preventDefault()
    if (form.end <= form.start) {
      setError(t('Bitiş saati başlangıçtan sonra olmalı.', 'The end time must be after the start time.'))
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
      t(`"${form.title.trim()}" eklendi.`, `"${form.title.trim()}" added.`),
    )
  }

  return (
    <PageShell
      title={examsOnly ? t('Sınav takvimi', 'Exam calendar') : t('Ders programı', 'Schedule')}
      description={
        examsOnly
          ? t('Sınavlarda sınıf daha erken ve bir kademe güçlü hazırlanır. Saatler İstanbul saatiyle.', 'For exams the room is prepared earlier and one level stronger. Times are in Istanbul time.')
          : t('Dersler ve sınavlar. Saatler İstanbul saatiyle.', 'Lessons and exams. Times are in Istanbul time.')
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
          {t('Sınıf', 'Room')}
          <select value={roomFilter} onChange={(event) => setRoomFilter(event.target.value)}>
            <option value="">{t('Tümü', 'All')}</option>
            {rooms.map((room) => (
              <option key={room.id} value={room.id}>
                {room.name}
              </option>
            ))}
          </select>
        </label>
        <label className="field checkbox">
          <input type="checkbox" checked={showPast} onChange={(event) => setShowPast(event.target.checked)} />
          {examsOnly ? t('Geçmiş sınavları da göster', 'Also show past exams') : t('Geçmiş dersleri de göster', 'Also show past lessons')}
        </label>
      </div>

      {!lessons && !error && <div className="placeholder">{t('Yükleniyor…', 'Loading…')}</div>}
      {lessons && (
        <div className="panel table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th scope="col">{t('Tarih', 'Date')}</th>
                <th scope="col">{t('Saat', 'Time')}</th>
                <th scope="col">{t('Sınıf', 'Room')}</th>
                <th scope="col">{t('Ders', 'Lesson')}</th>
                <th scope="col">{t('Beklenen', 'Expected')}</th>
                <th scope="col">{t('Durum', 'Status')}</th>
                <th scope="col">
                  <span className="visually-hidden">{t('İşlem', 'Action')}</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {visible.length === 0 && (
                <tr>
                  <td colSpan={7} className="muted-text">
                    {examsOnly
                      ? t('Gösterilecek sınav yok.', 'No exams to show.')
                      : lessons.length === 0
                        ? t('Henüz ders eklenmemiş.', 'No lessons added yet.')
                        : t('Bu süzgece uyan ders yok.', 'No lessons match this filter.')}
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
                    {lesson.title} {lesson.is_exam && <span className="badge">{t('Sınav', 'Exam')}</span>}
                  </td>
                  <td>{lesson.expected_count} {t('kişi', 'people')}</td>
                  <td>{lesson.cancelled ? t('İptal', 'Cancelled') : t('Planlı', 'Planned')}</td>
                  <td className="row-actions">
                    <button
                      type="button"
                      className="button secondary inline"
                      disabled={busy !== null}
                      onClick={() =>
                        change(
                          lesson,
                          { cancelled: !lesson.cancelled },
                          lesson.cancelled ? t(`${noun} yeniden planlandı.`, `${noun} planned again.`) : t(`${noun} iptal edildi; sınıf hazırlanmayacak.`, `${noun} cancelled; the room will not be prepared.`),
                        )
                      }
                    >
                      {lesson.cancelled ? t('Geri al', 'Restore') : t('İptal et', 'Cancel')}
                    </button>
                    <button
                      type="button"
                      className="button secondary inline"
                      disabled={busy !== null}
                      onClick={() =>
                        change(lesson, { is_exam: !lesson.is_exam }, lesson.is_exam ? t('Derse çevrildi.', 'Changed to a lesson.') : t('Sınava çevrildi; sınıf daha erken hazırlanacak.', 'Changed to an exam; the room will be prepared earlier.'))
                      }
                    >
                      {lesson.is_exam ? t('Derse çevir', 'Make lesson') : t('Sınava çevir', 'Make exam')}
                    </button>
                    <button
                      type="button"
                      className="button secondary inline danger"
                      disabled={busy !== null}
                      onClick={() => remove(lesson)}
                    >
                      {t('Sil', 'Delete')}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <form className="panel" onSubmit={add}>
        <h2>{t(`${noun} ekle`, `Add ${noun.toLowerCase()}`)}</h2>
        <div className="form-grid">
          <label className="field">
            {t('Sınıf', 'Room')}
            <select required value={form.room_id} onChange={(event) => setForm({ ...form, room_id: event.target.value })}>
              <option value="" disabled>
                {t('Seçin', 'Choose')}
              </option>
              {rooms.map((room) => (
                <option key={room.id} value={room.id}>
                  {room.name}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            {t('Ders', 'Lesson')}
            <input
              required
              maxLength={128}
              placeholder={t('Veri Yapıları', 'Data Structures')}
              value={form.title}
              onChange={(event) => setForm({ ...form, title: event.target.value })}
            />
          </label>
          <label className="field">
            {t('Tarih', 'Date')}
            <input type="date" required value={form.date} onChange={(event) => setForm({ ...form, date: event.target.value })} />
          </label>
          <label className="field">
            {t('Başlangıç', 'Start')}
            <input type="time" required value={form.start} onChange={(event) => setForm({ ...form, start: event.target.value })} />
          </label>
          <label className="field">
            {t('Bitiş', 'End')}
            <input type="time" required value={form.end} onChange={(event) => setForm({ ...form, end: event.target.value })} />
          </label>
          <label className="field">
            {t('Beklenen kişi sayısı', 'Expected number of people')}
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
              {t('Sınav (daha erken ön soğutma)', 'Exam (earlier pre-cooling)')}
            </label>
          )}
        </div>
        <button className="button inline" type="submit" disabled={busy !== null}>
          {busy === 'new' ? t('Ekleniyor…', 'Adding…') : t(`${noun} ekle`, `Add ${noun.toLowerCase()}`)}
        </button>
      </form>
    </PageShell>
  )
}
