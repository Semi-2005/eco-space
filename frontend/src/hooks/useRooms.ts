import { useEffect, useState } from 'react'
import { getRooms, type Room } from '../api/client'

const POLL_MS = 2000
const TIMEOUT_MS = 8000

/**
 * Sınıfları düzenli aralıkla okur. Bağlantı koparsa son bilinen liste kalır ve
 * `failed` true olur; bağlantı gelince kendiliğinden düzelir.
 */
export function useRooms() {
  const [rooms, setRooms] = useState<Room[] | null>(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    const unmount = new AbortController()
    let timer: number | undefined

    async function poll() {
      try {
        const next = await getRooms(AbortSignal.any([unmount.signal, AbortSignal.timeout(TIMEOUT_MS)]))
        if (unmount.signal.aborted) return
        setRooms(next)
        setFailed(false)
      } catch {
        if (unmount.signal.aborted) return
        setFailed(true)
      }
      timer = window.setTimeout(poll, POLL_MS)
    }

    void poll()
    return () => {
      unmount.abort()
      window.clearTimeout(timer)
    }
  }, [])

  return { rooms, failed }
}
