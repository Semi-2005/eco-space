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

type Row = {
  room: RoomInfo
  name: string
  capacity: string
  has_iot: boolean
  light?: Device
  ac?: Device
  light_w: string
  ac_w: string
}

const EMPTY_FORM = { id: '', name: '', capacity: '', has_iot: true, light_w: '', ac_w: '' }

function toRows(rooms: RoomInfo[], devices: Device[]): Row[] {
  return rooms.map((room) => {
    const light = devices.find((d) => d.room_id === room.id && d.kind === 'light')
    const ac = devices.find((d) => d.room_id === room.id && d.kind === 'ac')
    return {
      room,
      name: room.name,
      capacity: String(room.capacity),
      has_iot: room.has_iot,
      light,
      ac,
      light_w: String(light?.power_w ?? 0),
      ac_w: String(ac?.power_w ?? 0),
    }
  })
}

function changed(row: Row) {
  return (
    row.name !== row.room.name ||
    Number(row.capacity) !== row.room.capacity ||
    row.has_iot !== row.room.has_iot ||
    Number(row.light_w) !== (row.light?.power_w ?? 0) ||
    Number(row.ac_w) !== (row.ac?.power_w ?? 0)
  )
}

export default function AdminRooms() {
  const [rows, setRows] = useState<Row[] | null>(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState<string | null>(null)

  const fetchRows = () => Promise.all([getRoomList(), getDevices()]).then(([rooms, devices]) => toRows(rooms, devices))
  const load = async () => setRows(await fetchRows())

  useEffect(() => {
    fetchRows()
      .then(setRows)
      .catch((cause) => setError(errorText(cause)))
  }, [])

  function edit(id: string, patch: Partial<Row>) {
    setRows((current) => current?.map((row) => (row.room.id === id ? { ...row, ...patch } : row)) ?? null)
  }

  async function run(key: string, action: () => Promise<unknown>, success: string) {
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

  function save(row: Row) {
    return run(
      row.room.id,
      async () => {
        const changes: Record<string, unknown> = {}
        if (row.name !== row.room.name) changes.name = row.name
        if (Number(row.capacity) !== row.room.capacity) changes.capacity = Number(row.capacity)
        if (row.has_iot !== row.room.has_iot) changes.has_iot = row.has_iot
        if (Object.keys(changes).length > 0) await updateRoom(row.room.id, changes)
        if (row.light && Number(row.light_w) !== row.light.power_w) await updateDevice(row.light.id, Number(row.light_w))
        if (row.ac && Number(row.ac_w) !== row.ac.power_w) await updateDevice(row.ac.id, Number(row.ac_w))
      },
      `${row.room.id} kaydedildi.`,
    )
  }

  function remove(row: Row) {
    const ok = window.confirm(
      `${row.room.id} silinsin mi? Sınıfın cihazları, sayımları, dersleri ve görevleri de silinir. Bu geri alınamaz.`,
    )
    if (ok) void run(row.room.id, () => deleteRoom(row.room.id), `${row.room.id} silindi.`)
  }

  function add(event: FormEvent) {
    event.preventDefault()
    const id = form.id.trim()
    void run(
      'new',
      async () => {
        await createRoom({
          id,
          name: form.name.trim() || null,
          capacity: Number(form.capacity),
          has_iot: form.has_iot,
          light_w: Number(form.light_w || 0),
          ac_w: Number(form.ac_w || 0),
        })
        setForm(EMPTY_FORM)
      },
      form.has_iot
        ? `${id} eklendi. Simüle cihazları için simülatörü --rooms ile bu sınıfı da içerecek şekilde yeniden başlatın.`
        : `${id} eklendi.`,
    )
  }

  return (
    <PageShell title="Sınıflar ve cihazlar" description="Sınıf kapasiteleri, IoT durumu ve cihaz güçleri (enerji hesabı için).">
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
      {!rows && !error && <div className="placeholder">Yükleniyor…</div>}
      {rows && (
        <div className="panel table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th scope="col">Kod</th>
                <th scope="col">Ad</th>
                <th scope="col">Kapasite</th>
                <th scope="col">IoT</th>
                <th scope="col">Işık (W)</th>
                <th scope="col">Klima (W)</th>
                <th scope="col">
                  <span className="visually-hidden">İşlem</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {rows.length === 0 && (
                <tr>
                  <td colSpan={7} className="muted-text">
                    Henüz sınıf yok.
                  </td>
                </tr>
              )}
              {rows.map((row) => (
                <tr key={row.room.id}>
                  <th scope="row">{row.room.id}</th>
                  <td>
                    <input
                      aria-label={`${row.room.id} adı`}
                      required
                      maxLength={64}
                      value={row.name}
                      onChange={(event) => edit(row.room.id, { name: event.target.value })}
                    />
                  </td>
                  <td>
                    <input
                      type="number"
                      min={1}
                      step={1}
                      required
                      aria-label={`${row.room.id} kapasitesi`}
                      value={row.capacity}
                      onChange={(event) => edit(row.room.id, { capacity: event.target.value })}
                    />
                  </td>
                  <td>
                    <input
                      type="checkbox"
                      aria-label={`${row.room.id} IoT var`}
                      checked={row.has_iot}
                      onChange={(event) => edit(row.room.id, { has_iot: event.target.checked })}
                    />
                  </td>
                  <td>
                    <input
                      type="number"
                      min={0}
                      step="any"
                      aria-label={`${row.room.id} ışık gücü`}
                      value={row.light_w}
                      onChange={(event) => edit(row.room.id, { light_w: event.target.value })}
                    />
                  </td>
                  <td>
                    <input
                      type="number"
                      min={0}
                      step="any"
                      aria-label={`${row.room.id} klima gücü`}
                      value={row.ac_w}
                      onChange={(event) => edit(row.room.id, { ac_w: event.target.value })}
                    />
                  </td>
                  <td className="row-actions">
                    <button
                      type="button"
                      className="button inline"
                      disabled={!changed(row) || busy !== null}
                      onClick={() => void save(row)}
                    >
                      {busy === row.room.id ? 'Kaydediliyor…' : 'Kaydet'}
                    </button>
                    <button
                      type="button"
                      className="button secondary inline danger"
                      disabled={busy !== null}
                      onClick={() => remove(row)}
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
        <h2>Sınıf ekle</h2>
        <div className="form-grid">
          <label className="field">
            Kod
            <input
              required
              pattern="[A-Za-z0-9_\-]{1,16}"
              title="Harf, rakam, - ve _; en fazla 16 karakter"
              placeholder="B206"
              value={form.id}
              onChange={(event) => setForm({ ...form, id: event.target.value })}
            />
          </label>
          <label className="field">
            Ad (isteğe bağlı)
            <input maxLength={64} value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} />
          </label>
          <label className="field">
            Kapasite
            <input
              type="number"
              min={1}
              step={1}
              required
              value={form.capacity}
              onChange={(event) => setForm({ ...form, capacity: event.target.value })}
            />
          </label>
          <label className="field">
            Işık gücü (W)
            <input
              type="number"
              min={0}
              step="any"
              value={form.light_w}
              onChange={(event) => setForm({ ...form, light_w: event.target.value })}
            />
          </label>
          <label className="field">
            Klima gücü (W)
            <input
              type="number"
              min={0}
              step="any"
              value={form.ac_w}
              onChange={(event) => setForm({ ...form, ac_w: event.target.value })}
            />
          </label>
          <label className="field checkbox">
            <input
              type="checkbox"
              checked={form.has_iot}
              onChange={(event) => setForm({ ...form, has_iot: event.target.checked })}
            />
            IoT var (cihazlar uzaktan yönetilir)
          </label>
        </div>
        <button className="button inline" type="submit" disabled={busy !== null}>
          {busy === 'new' ? 'Ekleniyor…' : 'Sınıf ekle'}
        </button>
      </form>
    </PageShell>
  )
}
