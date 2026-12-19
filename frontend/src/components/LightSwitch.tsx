import { useEffect, useState } from 'react'
import { setLight, type Room } from '../api/client'
import { t } from '../i18n'

const CONFIRM_MS = 8000

/**
 * Işık satırı: durumu gösterir, elle açıp kapatır. Gösterilen durum her zaman cihazın bildirdiğidir:
 * komut gönderilince cihaz yeni durumunu bildirene kadar beklenir.
 */
export default function LightSwitch({ room, on }: { room: Room; on: boolean }) {
  const [target, setTarget] = useState<boolean | null>(null)
  const [error, setError] = useState<string | null>(null)
  if (target === on) setTarget(null) // cihaz istenen duruma geçti
  const waiting = target !== null && target !== on

  useEffect(() => {
    if (!waiting) return
    const timer = window.setTimeout(() => {
      setTarget(null)
      setError(t('Cihaz yanıt vermedi.', 'The device did not respond.'))
    }, CONFIRM_MS)
    return () => window.clearTimeout(timer)
  }, [waiting])

  async function toggle() {
    setError(null)
    setTarget(!on)
    try {
      await setLight(room.id, !on)
    } catch (cause) {
      setTarget(null)
      setError(cause instanceof TypeError ? t('Sunucuya bağlanılamıyor.', 'Cannot connect to the server.') : (cause as Error).message)
    }
  }

  return (
    <div className="device">
      <dt>{t('Işık', 'Light')}</dt>
      <dd className={on ? 'on' : undefined}>{on ? t('Açık', 'On') : t('Kapalı', 'Off')}</dd>
      <dd>
        <button
          type="button"
          className="button secondary inline"
          aria-label={t(`${room.name} ışığını ${on ? 'kapat' : 'aç'}`, `Turn ${on ? 'off' : 'on'} the light in ${room.name}`)}
          disabled={waiting}
          onClick={() => void toggle()}
        >
          {waiting ? t('Bekleniyor…', 'Waiting…') : on ? t('Kapat', 'Turn off') : t('Aç', 'Turn on')}
        </button>
      </dd>
      {error && (
        <dd className="device-error" role="alert">
          {error}
        </dd>
      )}
    </div>
  )
}
