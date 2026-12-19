import { useEffect, useState, type FormEvent } from 'react'
import { ApiError, errorText, getSettings, updateSettings, type Setting, type TierBand } from '../../api/admin'
import PageShell from '../../components/PageShell'
import { formatNumber } from '../../format'

/** Sayı olarak düzenlenen ayarlar; anahtarlar backend'deki app/settings_catalog.py ile aynı. */
const NUMBER_FIELDS = [
  { key: 'light_off_after_min', label: 'Işık', unit: 'dakika' },
  { key: 'ac_off_after_min', label: 'Klima', unit: 'dakika' },
  { key: 'task_after_min', label: "Görevliye görev (IoT'siz sınıf)", unit: 'dakika' },
  { key: 'occupancy_stale_sec', label: 'Sayım zaman aşımı', unit: 'saniye' },
  { key: 'alert_camera_min', label: 'Yönetici uyarısı: kamera kesildi', unit: 'dakika' },
  { key: 'alert_task_min', label: 'Yönetici uyarısı: görev gecikti', unit: 'dakika' },
] as const

type TierRow = { min_pct: string; tier: string; target_c: string }

const toRow = (band: TierBand): TierRow => ({
  min_pct: String(band.min_pct),
  tier: String(band.tier),
  target_c: String(band.target_c),
})

const toBand = (row: TierRow): TierBand => ({
  min_pct: Number(row.min_pct),
  tier: Number(row.tier),
  target_c: Number(row.target_c),
})

function rangeText(rows: TierRow[], index: number) {
  const start = Number(rows[index].min_pct)
  const next = rows[index + 1]
  return next ? `%${formatNumber(start)} – %${formatNumber(Number(next.min_pct))} altı` : `%${formatNumber(start)} ve üstü`
}

export default function AdminRules() {
  const [settings, setSettings] = useState<Setting[] | null>(null)
  const [values, setValues] = useState<Record<string, string>>({})
  const [tiers, setTiers] = useState<TierRow[]>([])
  const [loadError, setLoadError] = useState<string | null>(null)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null)
  const [busy, setBusy] = useState(false)

  function apply(next: Setting[]) {
    setSettings(next)
    const byKey = Object.fromEntries(next.map((s) => [s.key, s.value]))
    setValues(Object.fromEntries(NUMBER_FIELDS.map(({ key }) => [key, String(byKey[key] ?? '')])))
    setTiers(((byKey.ac_tiers as TierBand[] | undefined) ?? []).map(toRow))
  }

  useEffect(() => {
    getSettings()
      .then(apply)
      .catch((cause) => setLoadError(errorText(cause)))
  }, [])

  const find = (key: string) => settings?.find((s) => s.key === key)

  async function save(event: FormEvent) {
    event.preventDefault()
    if (!settings) return
    const changes: Record<string, unknown> = {}
    for (const { key } of NUMBER_FIELDS) {
      const value = Number(values[key])
      if (values[key].trim() === '' || Number.isNaN(value)) changes[key] = values[key]
      else if (value !== find(key)?.value) changes[key] = value
    }
    const bands = tiers.map(toBand)
    if (JSON.stringify(bands) !== JSON.stringify(find('ac_tiers')?.value)) changes.ac_tiers = bands

    setErrors({})
    setMessage(null)
    if (Object.keys(changes).length === 0) {
      setMessage({ ok: true, text: 'Değişiklik yok.' })
      return
    }
    setBusy(true)
    try {
      apply(await updateSettings(changes))
      setMessage({ ok: true, text: 'Kaydedildi. Karar motoru yeni değerleri birkaç saniye içinde kullanır.' })
    } catch (cause) {
      if (cause instanceof ApiError) setErrors(cause.fields)
      setMessage({ ok: false, text: errorText(cause) })
    } finally {
      setBusy(false)
    }
  }

  function setTier(index: number, field: keyof TierRow, value: string) {
    setTiers((rows) => rows.map((row, i) => (i === index ? { ...row, [field]: value } : row)))
  }

  function addTier() {
    setTiers((rows) => {
      const last = rows.at(-1)
      const start = last ? Math.min(100, Number(last.min_pct) + 20) : 0
      return [...rows, { min_pct: String(start), tier: String(Number(last?.tier ?? 0) + 1), target_c: last?.target_c ?? '24' }]
    })
  }

  function resetTiers() {
    const defaults = find('ac_tiers')?.default as TierBand[] | undefined
    if (defaults) setTiers(defaults.map(toRow))
  }

  return (
    <PageShell title="Kurallar" description="Bekleme süreleri ve doluluk kademeleri. Değişiklik yeniden başlatmadan uygulanır.">
      {loadError && (
        <p className="alert" role="alert">
          {loadError}
        </p>
      )}
      {!settings && !loadError && <div className="placeholder">Yükleniyor…</div>}
      {settings && (
        <form onSubmit={(event) => void save(event)}>
          <fieldset className="panel">
            <legend>Bekleme süreleri</legend>
            <p className="muted-text">Süre, sınıfın boşaldığı ya da cihazın açıldığı andan (hangisi sonraysa) sayılır.</p>
            <div className="form-grid">
              {NUMBER_FIELDS.map(({ key, label, unit }) => (
                <label key={key} className="field">
                  {label}
                  <span className="input-unit">
                    <input
                      type="number"
                      inputMode="decimal"
                      step="any"
                      min={0}
                      required
                      value={values[key] ?? ''}
                      onChange={(event) => setValues((v) => ({ ...v, [key]: event.target.value }))}
                      aria-invalid={Boolean(errors[key])}
                    />
                    <span>{unit}</span>
                  </span>
                  <span className="hint">
                    {find(key)?.description}. Varsayılan: {formatNumber(Number(find(key)?.default), 4)} {unit}.
                  </span>
                  {errors[key] && <span className="error-text">{errors[key]}</span>}
                </label>
              ))}
            </div>
          </fieldset>

          <fieldset className="panel">
            <legend>Doluluk kademeleri</legend>
            <p className="muted-text">
              Klima açıkken kademesi ve hedef sıcaklığı doluluk yüzdesine (kişi / kapasite) göre ayarlanır. İlk kademe
              %0'dan başlar; yüzdeler artan sırada olmalı. Hedef 10–35 °C arası.
            </p>
            <table className="table">
              <thead>
                <tr>
                  <th scope="col">Doluluk (%'den itibaren)</th>
                  <th scope="col">Aralık</th>
                  <th scope="col">Kademe</th>
                  <th scope="col">Hedef (°C)</th>
                  <th scope="col">
                    <span className="visually-hidden">İşlem</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {tiers.map((row, index) => (
                  <tr key={index}>
                    <td>
                      <input
                        type="number"
                        step="any"
                        min={0}
                        max={100}
                        required
                        aria-label={`${index + 1}. kademenin başladığı doluluk yüzdesi`}
                        value={row.min_pct}
                        disabled={index === 0}
                        onChange={(event) => setTier(index, 'min_pct', event.target.value)}
                      />
                    </td>
                    <td className="muted-text">{rangeText(tiers, index)}</td>
                    <td>
                      <input
                        type="number"
                        step={1}
                        min={1}
                        max={10}
                        required
                        aria-label={`${index + 1}. kademe`}
                        value={row.tier}
                        onChange={(event) => setTier(index, 'tier', event.target.value)}
                      />
                    </td>
                    <td>
                      <input
                        type="number"
                        step="any"
                        min={10}
                        max={35}
                        required
                        aria-label={`${index + 1}. kademenin hedef sıcaklığı`}
                        value={row.target_c}
                        onChange={(event) => setTier(index, 'target_c', event.target.value)}
                      />
                    </td>
                    <td>
                      {index > 0 && (
                        <button
                          type="button"
                          className="button secondary inline"
                          onClick={() => setTiers((rows) => rows.filter((_, i) => i !== index))}
                        >
                          Sil
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {errors.ac_tiers && <p className="error-text">{errors.ac_tiers}</p>}
            <div className="actions">
              <button type="button" className="button secondary inline" onClick={addTier} disabled={tiers.length >= 10}>
                Kademe ekle
              </button>
              <button type="button" className="button secondary inline" onClick={resetTiers}>
                Varsayılan kademeler
              </button>
            </div>
          </fieldset>

          {message && (
            <p className={message.ok ? 'success' : 'alert'} role={message.ok ? 'status' : 'alert'}>
              {message.text}
            </p>
          )}
          <button className="button inline" type="submit" disabled={busy}>
            {busy ? 'Kaydediliyor…' : 'Kaydet'}
          </button>
        </form>
      )}
    </PageShell>
  )
}
