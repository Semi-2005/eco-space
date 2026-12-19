import { useEffect, useState, type FormEvent } from 'react'
import { ApiError, errorText, getSettings, updateSettings, type Setting, type TierBand } from '../../api/admin'
import Icon from '../../components/Icon'
import { TRASH } from '../../components/icons'
import PageShell from '../../components/PageShell'
import SaveBar, { type SaveMessage } from '../../components/SaveBar'
import SettingsForm from '../../components/SettingsForm'
import { formatNumber } from '../../format'
import { t } from '../../i18n'
import VenueSwitch from './VenueSwitch'

const SAVED = t(
  'Kaydedildi. Karar motoru yeni değerleri birkaç saniye içinde kullanır.',
  'Saved. The decision engine uses the new values within a few seconds.',
)
const MINUTES = t('dakika', 'minutes')

const GROUPS = [
  {
    legend: t('Bekleme süreleri', 'Waiting times'),
    note: t(
      'Süre, sınıfın boşaldığı ya da cihazın açıldığı andan (hangisi sonraysa) sayılır.',
      'Time is counted from when the room became empty or the device was turned on, whichever is later.',
      'Süre, odanın boşaldığı ya da cihazın açıldığı andan (hangisi sonraysa) sayılır.',
    ),
    fields: [
      { key: 'light_off_after_min', label: t('Işık', 'Light'), unit: MINUTES },
      { key: 'ac_off_after_min', label: t('Klima', 'AC'), unit: MINUTES },
      { key: 'task_after_min', label: t("Görevliye görev (IoT'siz sınıf)", 'Staff task (room without IoT)', "Görevliye görev (IoT'siz oda)"), unit: MINUTES },
    ],
  },
  {
    legend: t('Sayım ve uyarılar', 'Counting and alerts'),
    fields: [
      { key: 'occupancy_stale_sec', label: t('Sayım zaman aşımı', 'Count timeout'), unit: t('saniye', 'seconds') },
      { key: 'alert_camera_min', label: t('Yönetici uyarısı: kamera kesildi', 'Admin alert: camera lost'), unit: MINUTES },
      { key: 'alert_task_min', label: t('Yönetici uyarısı: görev gecikti', 'Admin alert: task overdue'), unit: MINUTES },
    ],
  },
]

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

/** Kademelerin %0–100 doluluktaki payı; yazdıkça güncellenir. */
function TierStrip({ rows }: { rows: TierRow[] }) {
  return (
    <div className="tier-strip" aria-hidden="true">
      {rows.map((row, index) => {
        const width = Math.max(0, Number(rows[index + 1]?.min_pct ?? 100) - Number(row.min_pct))
        return (
          <span key={index} style={{ flexGrow: width, opacity: 0.45 + (0.55 * (index + 1)) / rows.length }}>
            {width >= 12 && `${formatNumber(Number(row.target_c))} °C`}
          </span>
        )
      })}
    </div>
  )
}

/** Doluluk kademeleri; bekleme sürelerinden ayrı kaydedilir. */
function TierEditor() {
  const [setting, setSetting] = useState<Setting | null>(null)
  const [edited, setEdited] = useState<TierRow[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [message, setMessage] = useState<SaveMessage | null>(null)
  const [busy, setBusy] = useState(false)

  const pick = (settings: Setting[]) => setSetting(settings.find(({ key }) => key === 'ac_tiers') ?? null)

  useEffect(() => {
    getSettings()
      .then(pick)
      .catch(() => undefined) // aynı hatayı üstteki form gösterir
  }, [])

  if (!setting) return null
  const saved = (setting.value as TierBand[]).map(toRow)
  const rows = edited ?? saved
  const changed = JSON.stringify(rows.map(toBand)) !== JSON.stringify(setting.value)

  function edit(next: TierRow[] | null) {
    setEdited(next)
    setError(null)
    setMessage(null)
  }

  const setTier = (index: number, field: keyof TierRow, value: string) =>
    edit(rows.map((row, i) => (i === index ? { ...row, [field]: value } : row)))

  function add() {
    const last = rows.at(-1)
    const start = last ? Math.min(100, Number(last.min_pct) + 20) : 0
    edit([...rows, { min_pct: String(start), tier: String(Number(last?.tier ?? 0) + 1), target_c: last?.target_c ?? '24' }])
  }

  async function save(event: FormEvent) {
    event.preventDefault()
    if (!changed) return
    setBusy(true)
    setError(null)
    try {
      pick(await updateSettings({ ac_tiers: rows.map(toBand) }))
      setEdited(null)
      setMessage({ ok: true, text: SAVED })
    } catch (cause) {
      if (cause instanceof ApiError) setError(cause.fields.ac_tiers ?? null)
      setMessage({ ok: false, text: errorText(cause) })
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={(event) => void save(event)}>
      <fieldset className="panel">
        <legend>{t('Doluluk kademeleri', 'Occupancy levels')}</legend>
        <p className="muted-text">
          {t(
            "Klima açıkken kademesi ve hedef sıcaklığı doluluk yüzdesine (kişi / kapasite) göre ayarlanır. İlk kademe %0'dan başlar; yüzdeler artan sırada olmalı. Hedef 10–35 °C arası.",
            'While the AC is on, its level and target temperature follow the occupancy percentage (people / capacity). The first level starts at 0%; percentages must increase. Target between 10 and 35 °C.',
          )}
        </p>
        <TierStrip rows={rows} />
        <table className="table tiers">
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
            {rows.map((row, index) => (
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
                <td className="muted-text">{rangeText(rows, index)}</td>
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
                      className="icon-button"
                      aria-label={t(`${index + 1}. kademeyi sil`, `Delete level ${index + 1}`)}
                      title={t('Sil', 'Delete')}
                      onClick={() => edit(rows.filter((_, i) => i !== index))}
                    >
                      <Icon>{TRASH}</Icon>
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {error && <p className="error-text">{error}</p>}
        <div className="actions">
          <button type="button" className="button secondary inline" onClick={add} disabled={rows.length >= 10}>
            {t('Kademe ekle', 'Add level')}
          </button>
          <button type="button" className="button secondary inline" onClick={() => edit((setting.default as TierBand[]).map(toRow))}>
            {t('Varsayılan kademeler', 'Default levels')}
          </button>
        </div>
      </fieldset>
      <SaveBar changes={changed ? 1 : 0} busy={busy} message={message} onUndo={() => edit(null)} />
    </form>
  )
}

export default function AdminRules() {
  return (
    <PageShell
      title={t('Kurallar', 'Rules')}
      description={t(
        'Bekleme süreleri ve doluluk kademeleri. Değişiklik yeniden başlatmadan uygulanır.',
        'Waiting times and occupancy levels. Changes apply without a restart.',
      )}
    >
      <VenueSwitch />
      <SettingsForm groups={GROUPS} savedText={SAVED} />
      <TierEditor />
    </PageShell>
  )
}
