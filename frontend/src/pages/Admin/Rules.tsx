import { useEffect, useState, type FormEvent } from 'react'
import { ApiError, errorText, getSettings, updateSettings, type Setting, type TierBand } from '../../api/admin'
import PageShell from '../../components/PageShell'
import { formatNumber } from '../../format'
import { settingDescription } from '../../i18n-server'
import { t } from '../../i18n'

/** Sayı olarak düzenlenen ayarlar; anahtarlar backend'deki app/settings_catalog.py ile aynı. */
const NUMBER_FIELDS = [
  { key: 'light_off_after_min', label: t('Işık', 'Light'), unit: t('dakika', 'minutes') },
  { key: 'ac_off_after_min', label: t('Klima', 'AC'), unit: t('dakika', 'minutes') },
  { key: 'task_after_min', label: t("Görevliye görev (IoT'siz sınıf)", 'Staff task (room without IoT)'), unit: t('dakika', 'minutes') },
  { key: 'occupancy_stale_sec', label: t('Sayım zaman aşımı', 'Count timeout'), unit: t('saniye', 'seconds') },
  { key: 'alert_camera_min', label: t('Yönetici uyarısı: kamera kesildi', 'Admin alert: camera lost'), unit: t('dakika', 'minutes') },
  { key: 'alert_task_min', label: t('Yönetici uyarısı: görev gecikti', 'Admin alert: task overdue'), unit: t('dakika', 'minutes') },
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
  return next
    ? t(
        `%${formatNumber(start)} – %${formatNumber(Number(next.min_pct))} altı`,
        `${formatNumber(start)}% to under ${formatNumber(Number(next.min_pct))}%`,
      )
    : t(`%${formatNumber(start)} ve üstü`, `${formatNumber(start)}% and above`)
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
      setMessage({ ok: true, text: t('Değişiklik yok.', 'Nothing to change.') })
      return
    }
    setBusy(true)
    try {
      apply(await updateSettings(changes))
      setMessage({ ok: true, text: t('Kaydedildi. Karar motoru yeni değerleri birkaç saniye içinde kullanır.', 'Saved. The decision engine uses the new values within a few seconds.') })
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
    <PageShell title={t('Kurallar', 'Rules')} description={t('Bekleme süreleri ve doluluk kademeleri. Değişiklik yeniden başlatmadan uygulanır.', 'Waiting times and occupancy levels. Changes apply without a restart.')}>
      {loadError && (
        <p className="alert" role="alert">
          {loadError}
        </p>
      )}
      {!settings && !loadError && <div className="placeholder">{t('Yükleniyor…', 'Loading…')}</div>}
      {settings && (
        <form onSubmit={(event) => void save(event)}>
          <fieldset className="panel">
            <legend>{t('Bekleme süreleri', 'Waiting times')}</legend>
            <p className="muted-text">{t('Süre, sınıfın boşaldığı ya da cihazın açıldığı andan (hangisi sonraysa) sayılır.', 'Time is counted from when the room became empty or the device was turned on, whichever is later.')}</p>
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
                    {settingDescription(find(key))}. {t('Varsayılan', 'Default')}: {formatNumber(Number(find(key)?.default), 4)} {unit}.
                  </span>
                  {errors[key] && <span className="error-text">{errors[key]}</span>}
                </label>
              ))}
            </div>
          </fieldset>

          <fieldset className="panel">
            <legend>{t('Doluluk kademeleri', 'Occupancy levels')}</legend>
            <p className="muted-text">
              {t(
                "Klima açıkken kademesi ve hedef sıcaklığı doluluk yüzdesine (kişi / kapasite) göre ayarlanır. İlk kademe %0'dan başlar; yüzdeler artan sırada olmalı. Hedef 10–35 °C arası.",
                'While the AC is on, its level and target temperature follow the occupancy percentage (people / capacity). The first level starts at 0%; percentages must increase. Target between 10 and 35 °C.',
              )}
            </p>
            <table className="table">
              <thead>
                <tr>
                  <th scope="col">{t("Doluluk (%'den itibaren)", 'Occupancy (from %)')}</th>
                  <th scope="col">{t('Aralık', 'Range')}</th>
                  <th scope="col">{t('Kademe', 'Level')}</th>
                  <th scope="col">{t('Hedef (°C)', 'Target (°C)')}</th>
                  <th scope="col">
                    <span className="visually-hidden">{t('İşlem', 'Action')}</span>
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
                        aria-label={t(`${index + 1}. kademenin başladığı doluluk yüzdesi`, `Occupancy percentage where level ${index + 1} starts`)}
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
                        aria-label={t(`${index + 1}. kademe`, `Level ${index + 1}`)}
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
                        aria-label={t(`${index + 1}. kademenin hedef sıcaklığı`, `Target temperature of level ${index + 1}`)}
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
                          {t('Sil', 'Delete')}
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
                {t('Kademe ekle', 'Add level')}
              </button>
              <button type="button" className="button secondary inline" onClick={resetTiers}>
                {t('Varsayılan kademeler', 'Default levels')}
              </button>
            </div>
          </fieldset>

          {message && (
            <p className={message.ok ? 'success' : 'alert'} role={message.ok ? 'status' : 'alert'}>
              {message.text}
            </p>
          )}
          <button className="button inline" type="submit" disabled={busy}>
            {busy ? t('Kaydediliyor…', 'Saving…') : t('Kaydet', 'Save')}
          </button>
        </form>
      )}
    </PageShell>
  )
}
