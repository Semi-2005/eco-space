import { useEffect, useState, type FormEvent } from 'react'
import { ApiError, errorText, getSettings, updateSettings, type Setting } from '../api/admin'
import { formatNumber } from '../format'
import { t } from '../i18n'
import { settingDescription } from '../i18n-server'
import SaveBar, { type SaveMessage } from './SaveBar'

export type SettingField = {
  /** backend'deki app/settings_catalog.py anahtarı */
  key: string
  label: string
  unit?: string
  /** Boş bırakılabilir; boşsa sunucuya null gider. */
  optional?: boolean
  /** Verilirse sayı kutusu yerine seçim listesi gösterilir. */
  options?: { value: number; label: string }[]
}

type Props = {
  groups: { legend: string; note?: string; fields: SettingField[] }[]
  /** Kaydedince gösterilen metin. */
  savedText?: string
  onSaved?: () => void
}

const asText = (value: unknown) => (value == null ? '' : String(value))
const asValue = (text: string) => (text.trim() === '' ? null : Number(text))

/**
 * Ayarları satır satır düzenler: solda adı ve açıklaması, sağda değeri. Yalnızca değişenleri
 * gönderir, sunucunun hatasını satırın altında gösterir; kaydetme çubuğu değişiklik olunca çıkar.
 */
export default function SettingsForm({ groups, savedText = t('Kaydedildi.', 'Saved.'), onSaved }: Props) {
  const [settings, setSettings] = useState<Setting[] | null>(null)
  const [edits, setEdits] = useState<Record<string, string>>({})
  const [loadError, setLoadError] = useState<string | null>(null)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [message, setMessage] = useState<SaveMessage | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    getSettings()
      .then(setSettings)
      .catch((cause) => setLoadError(errorText(cause)))
  }, [])

  const find = (key: string) => settings?.find((setting) => setting.key === key)
  const changes = Object.fromEntries(
    Object.entries(edits)
      .map(([key, text]) => [key, asValue(text)] as const)
      .filter(([key, value]) => value !== find(key)?.value),
  )

  function change(key: string, text: string) {
    setEdits((current) => ({ ...current, [key]: text }))
    setMessage(null)
  }

  function undo() {
    setEdits({})
    setErrors({})
    setMessage(null)
  }

  async function save(event: FormEvent) {
    event.preventDefault()
    if (Object.keys(changes).length === 0) return
    setErrors({})
    setMessage(null)
    setBusy(true)
    try {
      setSettings(await updateSettings(changes))
      setEdits({})
      setMessage({ ok: true, text: savedText })
      onSaved?.()
    } catch (cause) {
      if (cause instanceof ApiError) setErrors(cause.fields)
      setMessage({ ok: false, text: errorText(cause) })
    } finally {
      setBusy(false)
    }
  }

  if (loadError) {
    return (
      <p className="alert" role="alert">
        {loadError}
      </p>
    )
  }
  if (!settings) return <div className="placeholder">{t('Yükleniyor…', 'Loading…')}</div>

  return (
    <form onSubmit={(event) => void save(event)}>
      {groups.map(({ legend, note, fields }) => (
        <fieldset key={legend} className="panel">
          <legend>{legend}</legend>
          {note && <p className="muted-text">{note}</p>}
          {fields.map(({ key, label, unit, optional, options }) => {
            const setting = find(key)
            const value = edits[key] ?? asText(setting?.value)
            return (
              <div key={key} className={key in changes ? 'setting changed' : 'setting'}>
                <label htmlFor={key}>
                  {label}
                  {!options && <span className="hint">{settingDescription(setting)}.</span>}
                </label>
                <div className="setting-value">
                  {options ? (
                    <select id={key} value={value} onChange={(event) => change(key, event.target.value)}>
                      {options.map((option) => (
                        <option key={option.value} value={option.value}>
                          {option.label}
                        </option>
                      ))}
                    </select>
                  ) : (
                    <>
                      <span className="input-unit">
                        <input
                          id={key}
                          type="number"
                          inputMode="decimal"
                          step="any"
                          required={!optional}
                          value={value}
                          onChange={(event) => change(key, event.target.value)}
                          aria-invalid={Boolean(errors[key])}
                        />
                        <span>{unit}</span>
                      </span>
                      <span className="hint">
                        {t('Varsayılan', 'Default')}:{' '}
                        {typeof setting?.default === 'number' ? `${formatNumber(setting.default, 4)} ${unit}` : t('boş', 'empty')}
                      </span>
                    </>
                  )}
                </div>
                {errors[key] && <p className="error-text">{errors[key]}</p>}
              </div>
            )
          })}
        </fieldset>
      ))}
      <SaveBar changes={Object.keys(changes).length} busy={busy} message={message} onUndo={undo} />
    </form>
  )
}
