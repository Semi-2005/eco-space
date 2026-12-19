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
import RowMenu, { type RowAction } from '../../components/RowMenu'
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

const DAY_MS = 24 * 60 * 60 * 1000

/** "Bugün, 19 Aralık Cmt" gibi; listenin gün başlığı. */
function dayTitle(startsAt: string, now: number) {
  const day = formatDate(startsAt)
  if (day === formatDate(new Date(now))) return t(`Bugün, ${day}`, `Today, ${day}`)
  if (day === formatDate(new Date(now + DAY_MS))) return t(`Yarın, ${day}`, `Tomorrow, ${day}`)
  return day
}

/** Başlangıca göre sıralı dersleri günlere ayırır. */
function byDay(lessons: Lesson[]) {
  const days: { key: string; lessons: Lesson[] }[] = []
  for (const lesson of lessons) {
    const key = formatDate(lesson.starts_at)
    if (days.at(-1)?.key !== key) days.push({ key, lessons: [] })
    days.at(-1)!.lessons.push(lesson)
  }
  return days
}

/** `examsOnly`: sınav takvimi; yalnızca sınavları listeler ve ekler. */
export default function AdminSchedule({ examsOnly = false }: { examsOnly?: boolean }) {
  const noun = examsOnly ? t('Sınav', 'Exam', 'Önemli toplantı', 'Key meeting') : t('Ders', 'Lesson', 'Toplantı', 'Meeting')

  const [lessons, setLessons] = useState<Lesson[] | null>(null)
  const [rooms, setRooms] = useState<RoomInfo[]>([])
  const [roomFilter, setRoomFilter] = useState('')
  const [showPast, setShowPast] = useState(false)
  const [form, setForm] = useState(() => emptyForm(examsOnly))
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState<number | 'new' | null>(null)
  const [adding, setAdding] = useState(false)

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

  const roomName = (id: string) => rooms.find((room) => room.id === id)?.name ?? id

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
    if (window.confirm(t(`"${lesson.title}" (${roomName(lesson.room_id)}, ${formatDate(lesson.starts_at)}) silinsin mi? Bu geri alınamaz.`, `Delete "${lesson.title}" (${roomName(lesson.room_id)}, ${formatDate(lesson.starts_at)})? This cannot be undone.`))) {
      void run(lesson.id, () => deleteLesson(lesson.id), t(`${noun} silindi.`, `${noun} deleted.`))
    }
  }

  const actions = (lesson: Lesson): RowAction[] => [
    {
      label: lesson.cancelled ? t('Geri al', 'Restore') : t('İptal et', 'Cancel'),
      onSelect: () =>
        change(
          lesson,
          { cancelled: !lesson.cancelled },
          lesson.cancelled
            ? t(`${noun} yeniden planlandı.`, `${noun} planned again.`)
            : t(`${noun} iptal edildi; sınıf hazırlanmayacak.`, `${noun} cancelled; the room will not be prepared.`, `${noun} iptal edildi; oda hazırlanmayacak.`),
        ),
    },
    {
      label: lesson.is_exam ? t('Derse çevir', 'Make lesson', 'Önemli işaretini kaldır', 'Unmark as key') : t('Sınava çevir', 'Make exam', 'Önemli olarak işaretle', 'Mark as key'),
      onSelect: () =>
        change(
          lesson,
          { is_exam: !lesson.is_exam },
          lesson.is_exam
            ? t('Derse çevrildi.', 'Changed to a lesson.', 'Önemli işareti kaldırıldı.', 'No longer marked as key.')
            : t('Sınava çevrildi; sınıf daha erken hazırlanacak.', 'Changed to an exam; the room will be prepared earlier.', 'Önemli olarak işaretlendi; oda daha erken hazırlanacak.', 'Marked as key; the room will be prepared earlier.'),
        ),
    },
    { label: t('Sil', 'Delete'), danger: true, onSelect: () => remove(lesson) },
  ]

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
        setAdding(false)
        // Geçmiş saate eklenen ders süzgeçte kaybolmasın.
        if (Date.parse(istanbulToUtc(form.date, form.end)) < Date.now()) setShowPast(true)
      },
      t(`"${form.title.trim()}" eklendi.`, `"${form.title.trim()}" added.`),
    )
  }

  return (
    <PageShell
      title={examsOnly ? t('Sınav takvimi', 'Exam calendar', 'Önemli toplantılar', 'Key meetings') : t('Ders programı', 'Schedule', 'Toplantı takvimi', 'Meetings')}
      description={
        examsOnly
          ? t('Sınavlarda sınıf daha erken ve bir kademe güçlü hazırlanır. Saatler İstanbul saatiyle.', 'For exams the room is prepared earlier and one level stronger. Times are in Istanbul time.', 'Önemli toplantılarda oda daha erken ve bir kademe güçlü hazırlanır. Saatler İstanbul saatiyle.', 'For key meetings the room is prepared earlier and one level stronger. Times are in Istanbul time.')
          : t('Dersler ve sınavlar. Saatler İstanbul saatiyle.', 'Lessons and exams. Times are in Istanbul time.', 'Odaların toplantıları. Saatler İstanbul saatiyle.', 'Meetings in all rooms. Times are in Istanbul time.')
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
          {t('Sınıf', 'Room', 'Oda')}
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
          {examsOnly ? t('Geçmiş sınavları da göster', 'Also show past exams', 'Geçmiş toplantıları da göster', 'Also show past meetings') : t('Geçmiş dersleri de göster', 'Also show past lessons', 'Geçmiş toplantıları da göster', 'Also show past meetings')}
        </label>
        {!adding && (
          <button type="button" className="button inline push" onClick={() => setAdding(true)}>
            {t(`${noun} ekle`, `Add ${noun.toLowerCase()}`)}
          </button>
        )}
      </div>

      {!lessons && !error && <div className="placeholder">{t('Yükleniyor…', 'Loading…')}</div>}
      {adding && (
        <form className="panel" onSubmit={add}>
          <h2>{t(`${noun} ekle`, `Add ${noun.toLowerCase()}`)}</h2>
          <div className="form-grid">
            <label className="field">
              {t('Sınıf', 'Room', 'Oda')}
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
              {t('Ders', 'Lesson', 'Toplantı', 'Meeting')}
              <input
                required
                maxLength={128}
                placeholder={t('Veri Yapıları', 'Data Structures', 'Proje Toplantısı', 'Project Meeting')}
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
                {t('Sınav (daha erken ön soğutma)', 'Exam (earlier pre-cooling)', 'Önemli toplantı (daha erken ön soğutma)', 'Key meeting (earlier pre-cooling)')}
              </label>
            )}
          </div>
          <div className="actions">
            <button className="button inline" type="submit" disabled={busy !== null}>
              {busy === 'new' ? t('Ekleniyor…', 'Adding…') : t('Ekle', 'Add')}
            </button>
            <button className="button secondary inline" type="button" onClick={() => setAdding(false)} disabled={busy !== null}>
              {t('Vazgeç', 'Cancel')}
            </button>
          </div>
        </form>
      )}

      {lessons && visible.length === 0 && (
        <div className="placeholder">
          {examsOnly
            ? t('Gösterilecek sınav yok.', 'No exams to show.', 'Gösterilecek önemli toplantı yok.', 'No key meetings to show.')
            : lessons.length === 0
              ? t('Henüz ders eklenmemiş.', 'No lessons added yet.', 'Henüz toplantı eklenmemiş.', 'No meetings added yet.')
              : t('Bu süzgece uyan ders yok.', 'No lessons match this filter.', 'Bu süzgece uyan toplantı yok.', 'No meetings match this filter.')}
        </div>
      )}
      {byDay(visible).map((day) => (
        <section key={day.key} className="day">
          <h2>{dayTitle(day.lessons[0].starts_at, loadedAt)}</h2>
          <ul className="panel list">
            {day.lessons.map((lesson) => (
              <li key={lesson.id} className={lesson.cancelled ? 'cancelled' : undefined}>
                <div className="list-row lesson-row">
                  <span className="lesson-time">
                    {formatClock(lesson.starts_at)}–{formatClock(lesson.ends_at)}
                  </span>
                  <span className="lesson-name">
                    <span className="lesson-title">{lesson.title}</span>
                    {lesson.is_exam && <span className="badge strong">{t('Sınav', 'Exam', 'Önemli', 'Key')}</span>}
                  </span>
                  <span>{roomName(lesson.room_id)}</span>
                  <span>{t(`${lesson.expected_count} kişi`, `${lesson.expected_count} people`)}</span>
                  <span className="muted-text">{lesson.cancelled ? t('İptal', 'Cancelled') : t('Planlı', 'Planned')}</span>
                  <RowMenu
                    label={t(`${lesson.title} işlemleri`, `Actions for ${lesson.title}`)}
                    actions={actions(lesson)}
                    disabled={busy !== null}
                  />
                </div>
              </li>
            ))}
          </ul>
        </section>
      ))}

    </PageShell>
  )
}
