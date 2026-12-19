import { useEffect, useState } from 'react'
import { setLight, type Room } from '../api/client'

const CONFIRM_MS = 8000

/**
 * Sınıfın ışığını elle açıp kapatır. Gösterilen durum her zaman cihazın bildirdiğidir:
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
      setError('Cihaz yanıt vermedi.')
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
      setError(cause instanceof TypeError ? 'Sunucuya bağlanılamıyor.' : (cause as Error).message)
    }
  }

  return (
    <>
      <button
        type="button"
        className="button secondary light-switch"
        aria-label={`${room.name} ışığını ${on ? 'kapat' : 'aç'}`}
        disabled={waiting}
        onClick={() => void toggle()}
      >
        {waiting ? 'Bekleniyor…' : on ? 'Işığı kapat' : 'Işığı aç'}
      </button>
      {error && (
        <p className="muted-text" role="alert">
          {error}
        </p>
      )}
    </>
  )
}
