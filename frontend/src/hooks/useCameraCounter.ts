import { useCallback, useEffect, useRef, useState } from 'react'
import { sendFrame, type FrameResult } from '../api/client'

// docs/contracts.md, 1: 2 saniyede bir kare, uzun kenar en fazla 1280 piksel.
const INTERVAL_MS = 2000
const MAX_EDGE = 1280
const JPEG_QUALITY = 0.8
const TIMEOUT_MS = 10_000

export type CameraStatus = 'idle' | 'starting' | 'running'

function cameraErrorMessage(error: unknown): string {
  const name = error instanceof DOMException ? error.name : ''
  if (name === 'NotAllowedError') return 'Kamera izni verilmedi. Tarayıcı ayarlarından bu siteye kamera izni verin.'
  if (name === 'NotFoundError') return 'Bu cihazda kamera bulunamadı.'
  if (name === 'NotReadableError') return 'Kamera başka bir uygulama tarafından kullanılıyor.'
  return 'Kamera açılamadı.'
}

function sendErrorMessage(error: unknown): string {
  if (error instanceof DOMException && error.name === 'TimeoutError') return 'Sayım servisi zamanında yanıt vermedi.'
  if (error instanceof TypeError) return 'Sunucuya bağlanılamıyor.'
  return error instanceof Error ? error.message : 'Kare gönderilemedi.'
}

/** O anki kareyi bellekte küçültüp JPEG'e çevirir; hiçbir yere kaydetmez. */
function captureFrame(video: HTMLVideoElement, canvas: HTMLCanvasElement): Promise<Blob | null> {
  const scale = Math.min(1, MAX_EDGE / Math.max(video.videoWidth, video.videoHeight))
  canvas.width = Math.round(video.videoWidth * scale)
  canvas.height = Math.round(video.videoHeight * scale)
  canvas.getContext('2d')?.drawImage(video, 0, 0, canvas.width, canvas.height)
  return new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', JPEG_QUALITY))
}

/** Kamerayı açar ve kareleri sırayla sayım servisine gönderir. */
export function useCameraCounter() {
  const videoRef = useRef<HTMLVideoElement>(null)
  const sessionRef = useRef<AbortController | null>(null)
  const [status, setStatus] = useState<CameraStatus>('idle')
  const [result, setResult] = useState<(FrameResult & { at: Date }) | null>(null)
  const [error, setError] = useState<string | null>(null)

  const stop = useCallback(() => {
    sessionRef.current?.abort()
    sessionRef.current = null
    setStatus('idle')
    setResult(null)
    setError(null)
  }, [])

  useEffect(() => () => sessionRef.current?.abort(), [])

  async function start(roomId: string) {
    stop()
    if (!navigator.mediaDevices) {
      setError('Tarayıcı kamerayı yalnızca HTTPS adresinde açar. Sayfayı tünel adresinden açın.')
      return
    }

    const session = new AbortController()
    const { signal } = session
    sessionRef.current = session
    setStatus('starting')

    let stream: MediaStream
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: { facingMode: 'environment', width: { ideal: MAX_EDGE } },
      })
    } catch (cause) {
      if (signal.aborted) return
      stop()
      setError(cameraErrorMessage(cause))
      return
    }

    const release = () => stream.getTracks().forEach((track) => track.stop())
    const video = videoRef.current
    // İzin beklenirken durdurulduysa ya da sayfadan çıkıldıysa kamera açık kalmasın.
    if (signal.aborted || !video) {
      release()
      return
    }
    signal.addEventListener('abort', () => {
      release()
      video.srcObject = null
    })

    const [track] = stream.getVideoTracks()
    track.addEventListener('ended', () => {
      if (signal.aborted) return
      stop()
      setError('Kamera bağlantısı kesildi. Yeniden başlatın.')
    })

    video.srcObject = stream
    void video.play().catch(() => undefined) // Durdurulunca play() reddedilir, hata değildir.
    setStatus('running')
    keepScreenOn(signal)

    const canvas = document.createElement('canvas')
    while (!signal.aborted) {
      const startedAt = performance.now()
      // Sayfa arkadayken ya da kamera duraklayınca görüntü donar; donmuş kare yanlış sayı üretir.
      const live = !document.hidden && !track.muted && video.videoWidth > 0
      if (live) {
        try {
          const image = await captureFrame(video, canvas)
          if (image && !signal.aborted) {
            const counted = await sendFrame(roomId, image, AbortSignal.any([signal, AbortSignal.timeout(TIMEOUT_MS)]))
            if (signal.aborted) return
            setResult({ ...counted, at: new Date() })
            setError(null)
          }
        } catch (cause) {
          if (signal.aborted) return
          setResult(null)
          setError(sendErrorMessage(cause))
        }
      }
      // Görüntü henüz gelmediyse kısa aralıkla yeniden bak.
      const wait = live ? INTERVAL_MS - (performance.now() - startedAt) : 200
      await new Promise((resolve) => setTimeout(resolve, Math.max(0, wait)))
    }
  }

  return { videoRef, status, result, error, start, stop }
}

/** Telefon ekranı kapanırsa kamera durur; destekleyen tarayıcıda ekranı açık tutar. */
function keepScreenOn(signal: AbortSignal) {
  if (!('wakeLock' in navigator)) return
  let lock: WakeLockSentinel | null = null

  async function acquire() {
    if (document.hidden) return
    try {
      const next = await navigator.wakeLock.request('screen')
      if (signal.aborted) void next.release()
      else lock = next
    } catch {
      // Pil tasarrufu modunda reddedilebilir; sayım yine sürer.
    }
  }

  void acquire()
  // Sayfa arkaya geçince tarayıcı kilidi bırakır, dönünce yeniden alınır.
  document.addEventListener('visibilitychange', acquire, { signal })
  signal.addEventListener('abort', () => void lock?.release())
}
