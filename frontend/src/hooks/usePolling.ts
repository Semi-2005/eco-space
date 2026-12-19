import { useCallback, useEffect, useState } from 'react'

const TIMEOUT_MS = 8000

type State<T> = { data: T | null; loadedAt: number; failed: boolean }

/**
 * `load` sonucunu düzenli aralıkla yeniler. Bağlantı koparsa son bilinen veri kalır ve
 * `failed` true olur; bağlantı gelince kendiliğinden düzelir. `load` sabit bir fonksiyon
 * olmalı (modül düzeyinde ya da useCallback ile).
 */
export function usePolling<T>(load: (signal: AbortSignal) => Promise<T>, intervalMs: number) {
  const [state, setState] = useState<State<T>>({ data: null, loadedAt: 0, failed: false })
  const [turn, setTurn] = useState(0)

  useEffect(() => {
    const unmount = new AbortController()
    let timer: number | undefined

    async function poll() {
      try {
        const data = await load(AbortSignal.any([unmount.signal, AbortSignal.timeout(TIMEOUT_MS)]))
        if (unmount.signal.aborted) return
        setState({ data, loadedAt: Date.now(), failed: false })
      } catch {
        if (unmount.signal.aborted) return
        setState((previous) => ({ ...previous, failed: true }))
      }
      timer = window.setTimeout(poll, intervalMs)
    }

    void poll()
    return () => {
      unmount.abort()
      window.clearTimeout(timer)
    }
  }, [load, intervalMs, turn])

  /** Sıradaki turu beklemeden yeniden yükler. */
  const reload = useCallback(() => setTurn((value) => value + 1), [])

  return { ...state, reload }
}
