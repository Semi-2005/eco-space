import { useEffect, useState, type FormEvent } from 'react'
import { ApiError, errorText, getSettings, updateSettings, type Setting } from '../api/admin'
import { formatNumber } from '../format'
import { settingDescription } from '../i18n-server'
import { t } from '../i18n'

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
  onSaved?: () => void
}

const asText = (value: unknown) => (value == null ? '' : String(value))

/** Sayısal ayarları düzenler; yalnızca değişenleri gönderir, sunucunun hatasını alanın altında gösterir. */
export default function SettingsForm({ groups, onSaved }: Props) {
  const [settings, setSettings] = useState<Setting[] | null>(null)
  const [edits, setEdits] = useState<Record<string, string>>({})
  const [loadError, setLoadError] = useState<string | null>(null)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    getSettings()
      .then(setSettings)
      .catch((cause) => setLoadError(errorText(cause)))
  }, [])

  const find = (key: string) => settings?.find((setting) => setting.key === key)

  async function save(event: FormEvent) {
    event.preventDefault()
    const changes: Record<string, number | null> = {}
    for (const [key, text] of Object.entries(edits)) {
      const value = text.trim() === '' ? null : Number(text)
      if (value !== find(key)?.value) changes[key] = value
    }

    setErrors({})
    setMessage(null)
    if (Object.keys(changes).length === 0) {
      setMessage({ ok: true, text: t('Değişiklik yok.', 'Nothing to change.') })
      return
    }
    setBusy(true)
    try {
      setSettings(await updateSettings(changes))
      setEdits({})
      setMessage({ ok: true, text: t('Kaydedildi.', 'Saved.') })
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
          <div className="form-grid">
            {fields.map(({ key, label, unit, optional, options }) => {
              const setting = find(key)
              const value = edits[key] ?? asText(setting?.value)
              const change = (text: string) => setEdits((current) => ({ ...current, [key]: text }))
              return (
                <label key={key} className="field">
                  {label}
                  {options ? (
                    <select value={value} onChange={(event) => change(event.target.value)}>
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
                          type="number"
                          inputMode="decimal"
                          step="any"
                          required={!optional}
                          value={value}
                          onChange={(event) => change(event.target.value)}
                          aria-invalid={Boolean(errors[key])}
                        />
                        <span>{unit}</span>
                      </span>
                      <span className="hint">
                        {settingDescription(setting)}. {t('Varsayılan', 'Default')}: {typeof setting?.default === 'number' ? `${formatNumber(setting.default, 4)} ${unit}` : t('boş', 'empty')}.
                      </span>
                    </>
                  )}
                  {errors[key] && <span className="error-text">{errors[key]}</span>}
                </label>
              )
            })}
          </div>
        </fieldset>
      ))}

      {message && (
        <p className={message.ok ? 'success' : 'alert'} role={message.ok ? 'status' : 'alert'}>
          {message.text}
        </p>
      )}
      <button className="button inline" type="submit" disabled={busy}>
        {busy ? t('Kaydediliyor…', 'Saving…') : t('Kaydet', 'Save')}
      </button>
    </form>
  )
}
