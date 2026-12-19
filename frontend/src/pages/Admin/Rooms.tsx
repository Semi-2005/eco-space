import { useEffect, useState, type FormEvent } from 'react'
import {
  createRoom,
  deleteRoom,
  errorText,
  getDevices,
  getRoomList,
  updateDevice,
  updateRoom,
  type Device,
  type RoomInfo,
} from '../../api/admin'
import PageShell from '../../components/PageShell'
import { formatNumber } from '../../format'
import { t } from '../../i18n'

type Row = { room: RoomInfo; light?: Device; ac?: Device }
type Form = { id: string; name: string; capacity: string; has_iot: boolean; light_w: string; ac_w: string }

const EMPTY_FORM: Form = { id: '', name: '', capacity: '', has_iot: true, light_w: '', ac_w: '' }

const toForm = ({ room, light, ac }: Row): Form => ({
  id: room.id,
  name: room.name,
  capacity: String(room.capacity),
  has_iot: room.has_iot,
  light_w: String(light?.power_w ?? 0),
  ac_w: String(ac?.power_w ?? 0),
})

type RoomFormProps = {
  initial: Form
  isNew: boolean
  busy: boolean
  onSubmit: (form: Form) => void
  onCancel: () => void
  onDelete?: () => void
}

/** Sınıf ekleme ve düzenleme formu; kod yalnızca eklerken yazılır. */
function RoomForm({ initial, isNew, busy, onSubmit, onCancel, onDelete }: RoomFormProps) {
  const [form, setForm] = useState(initial)

  const number = (key: 'capacity' | 'light_w' | 'ac_w', label: string, capacity = false) => (
    <label className="field">
      {label}
      <input
        type="number"
        min={capacity ? 1 : 0}
        step={capacity ? 1 : 'any'}
        required={capacity}
        value={form[key]}
        onChange={(event) => setForm({ ...form, [key]: event.target.value })}
      />
    </label>
  )

  function submit(event: FormEvent) {
    event.preventDefault()
    onSubmit(form)
  }

  return (
    <form onSubmit={submit}>
      <div className="form-grid">
        {isNew && (
          <label className="field">
            {t('Kod', 'Code')}
            <input
              required
              autoFocus
              pattern="[A-Za-z0-9_\-]{1,16}"
              title={t('Harf, rakam, - ve _; en fazla 16 karakter', 'Letters, digits, - and _; at most 16 characters')}
              placeholder="B206"
              value={form.id}
              onChange={(event) => setForm({ ...form, id: event.target.value })}
            />
          </label>
        )}
        <label className="field">
          {isNew ? t('Ad (isteğe bağlı)', 'Name (optional)') : t('Ad', 'Name')}
          <input
            maxLength={64}
            required={!isNew}
            value={form.name}
            onChange={(event) => setForm({ ...form, name: event.target.value })}
          />
        </label>
        {number('capacity', t('Kapasite', 'Capacity'), true)}
        {number('light_w', t('Işık gücü (W)', 'Light power (W)'))}
        {number('ac_w', t('Klima gücü (W)', 'AC power (W)'))}
      </div>
      <label className="field checkbox">
        <input type="checkbox" checked={form.has_iot} onChange={(event) => setForm({ ...form, has_iot: event.target.checked })} />
        {t('IoT var (cihazlar uzaktan yönetilir)', 'Has IoT (devices are controlled remotely)')}
      </label>
      <div className="actions">
        <button className="button inline" type="submit" disabled={busy}>
          {busy ? t('Kaydediliyor…', 'Saving…') : isNew ? t('Ekle', 'Add') : t('Kaydet', 'Save')}
        </button>
        <button className="button secondary inline" type="button" onClick={onCancel} disabled={busy}>
          {t('Vazgeç', 'Cancel')}
        </button>
        {onDelete && (
          <button className="button secondary inline danger push" type="button" onClick={onDelete} disabled={busy}>
            {t('Sınıfı sil', 'Delete room', 'Odayı sil')}
          </button>
        )}
      </div>
    </form>
  )
}

export default function AdminRooms() {
  const [rows, setRows] = useState<Row[] | null>(null)
  /** Açık form: düzenlenen sınıfın kodu ya da yeni sınıf için 'new'. */
  const [open, setOpen] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const fetchRows = () =>
    Promise.all([getRoomList(), getDevices()]).then(([rooms, devices]) =>
      rooms.map((room): Row => {
        const device = (kind: string) => devices.find((d) => d.room_id === room.id && d.kind === kind)
        return { room, light: device('light'), ac: device('ac') }
      }),
    )

  useEffect(() => {
    fetchRows()
      .then(setRows)
      .catch((cause) => setError(errorText(cause)))
  }, [])

  function toggle(next: string | null) {
    setOpen(next)
    setError(null)
    setNotice(null)
  }

  async function run(action: () => Promise<unknown>, success: string) {
    setBusy(true)
    setError(null)
    setNotice(null)
    try {
      await action()
      setRows(await fetchRows())
      setOpen(null)
      setNotice(success)
    } catch (cause) {
      setError(errorText(cause))
    } finally {
      setBusy(false)
    }
  }

  function save({ room, light, ac }: Row, form: Form) {
    void run(
      async () => {
        const changes: Record<string, unknown> = {}
        if (form.name !== room.name) changes.name = form.name
        if (Number(form.capacity) !== room.capacity) changes.capacity = Number(form.capacity)
        if (form.has_iot !== room.has_iot) changes.has_iot = form.has_iot
        if (Object.keys(changes).length > 0) await updateRoom(room.id, changes)
        if (light && Number(form.light_w) !== light.power_w) await updateDevice(light.id, Number(form.light_w))
        if (ac && Number(form.ac_w) !== ac.power_w) await updateDevice(ac.id, Number(form.ac_w))
      },
      t(`${form.name} kaydedildi.`, `${form.name} saved.`),
    )
  }

  function remove({ room }: Row) {
    const ok = window.confirm(
      t(
        `${room.name} silinsin mi? Sınıfın cihazları, sayımları, dersleri ve görevleri de silinir. Bu geri alınamaz.`,
        `Delete ${room.name}? Its devices, counts, lessons and tasks are deleted too. This cannot be undone.`,
        `${room.name} silinsin mi? Odanın cihazları, sayımları, toplantıları ve görevleri de silinir. Bu geri alınamaz.`,
        `Delete ${room.name}? Its devices, counts, meetings and tasks are deleted too. This cannot be undone.`,
      ),
    )
    if (ok) void run(() => deleteRoom(room.id), t(`${room.name} silindi.`, `${room.name} deleted.`))
  }

  function add(form: Form) {
    const id = form.id.trim()
    void run(
      () =>
        createRoom({
          id,
          name: form.name.trim() || null,
          capacity: Number(form.capacity),
          has_iot: form.has_iot,
          light_w: Number(form.light_w || 0),
          ac_w: Number(form.ac_w || 0),
        }),
      form.has_iot
        ? t(
            `${id} eklendi. Simüle cihazları için simülatörü --rooms ile bu sınıfı da içerecek şekilde yeniden başlatın.`,
            `${id} added. For its simulated devices, restart the simulator with --rooms including this room.`,
            `${id} eklendi. Simüle cihazları için simülatörü --rooms ile bu odayı da içerecek şekilde yeniden başlatın.`,
          )
        : t(`${id} eklendi.`, `${id} added.`),
    )
  }

  return (
    <PageShell
      title={t('Sınıflar ve cihazlar', 'Rooms and devices', 'Odalar ve cihazlar')}
      description={t(
        'Sınıf kapasiteleri, IoT durumu ve cihaz güçleri (enerji hesabı için).',
        'Room capacities, IoT status and device power (for the energy calculation).',
        'Oda kapasiteleri, IoT durumu ve cihaz güçleri (enerji hesabı için).',
      )}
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
      {!rows && !error && <div className="placeholder">{t('Yükleniyor…', 'Loading…')}</div>}

      {rows && open !== 'new' && (
        <div className="toolbar">
          <button type="button" className="button inline push" onClick={() => toggle('new')}>
            {t('Sınıf ekle', 'Add room', 'Oda ekle')}
          </button>
        </div>
      )}
      {open === 'new' && (
        <section className="panel">
          <h2>{t('Sınıf ekle', 'Add room', 'Oda ekle')}</h2>
          <RoomForm initial={EMPTY_FORM} isNew busy={busy} onSubmit={add} onCancel={() => toggle(null)} />
        </section>
      )}

      {rows && (
        <ul className="panel list">
          {rows.length === 0 && <li className="muted-text">{t('Henüz sınıf yok.', 'No rooms yet.', 'Henüz oda yok.')}</li>}
          {rows.map((row) => {
            const { room, light, ac } = row
            return (
              <li key={room.id}>
                <div className="list-row room-row">
                  <div>
                    <strong>{room.name}</strong>
                    {room.name !== room.id && <span className="hint">{room.id}</span>}
                  </div>
                  <span>{t(`${room.capacity} kişilik`, `${room.capacity} seats`)}</span>
                  <span>
                    {t('Işık', 'Light')} {formatNumber(light?.power_w ?? 0)} W
                  </span>
                  <span>
                    {t('Klima', 'AC')} {formatNumber(ac?.power_w ?? 0)} W
                  </span>
                  <span className={room.has_iot ? 'badge strong' : 'badge'}>
                    {room.has_iot ? t('IoT var', 'IoT') : t('IoT yok', 'No IoT')}
                  </span>
                  <button
                    type="button"
                    className="button secondary inline"
                    aria-expanded={open === room.id}
                    aria-label={t(`${room.name} sınıfını düzenle`, `Edit room ${room.name}`, `Düzenle: ${room.name}`)}
                    onClick={() => toggle(open === room.id ? null : room.id)}
                  >
                    {open === room.id ? t('Kapat', 'Close') : t('Düzenle', 'Edit')}
                  </button>
                </div>
                {open === room.id && (
                  <div className="list-edit">
                    <RoomForm
                      initial={toForm(row)}
                      isNew={false}
                      busy={busy}
                      onSubmit={(form) => save(row, form)}
                      onCancel={() => toggle(null)}
                      onDelete={() => remove(row)}
                    />
                  </div>
                )}
              </li>
            )
          })}
        </ul>
      )}
    </PageShell>
  )
}
