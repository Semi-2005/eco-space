import type { components } from './schema'
import { serverError } from '../i18n-server'
import { t } from '../i18n'

export type Room = components['schemas']['RoomOut']
export type Lesson = components['schemas']['ScheduleOut']
export type Device = components['schemas']['DeviceOut']
export type Energy = components['schemas']['EnergyOut']
export type PrecoolPlan = components['schemas']['PrecoolOut']
export type Task = components['schemas']['TaskOut']
export type Weather = components['schemas']['WeatherOut']

/** Vision yanıtı (docs/contracts.md, 1). */
export type FrameResult = { count: number; raw: number }

async function getJson<T>(path: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(path, { signal })
  if (!response.ok) throw new Error(t(`Sunucu yanıt vermedi (HTTP ${response.status}).`, `The server did not respond (HTTP ${response.status}).`))
  return response.json()
}

export const getRooms = (signal: AbortSignal) => getJson<Room[]>('/api/rooms', signal)

/** Şu an süren ve önümüzdeki 24 saatte başlayacak dersler, başlangıç saatine göre sıralı. */
export function getUpcomingLessons(signal: AbortSignal): Promise<Lesson[]> {
  const now = Date.now()
  const query = new URLSearchParams({
    from: new Date(now).toISOString(),
    to: new Date(now + 24 * 60 * 60 * 1000).toISOString(),
  })
  return getJson(`/api/schedule?${query}`, signal)
}

export const getEnergy = (from: string, signal: AbortSignal) =>
  getJson<Energy>(`/api/energy?${new URLSearchParams({ from })}`, signal)

export const getDevices = (signal: AbortSignal) => getJson<Device[]>('/api/devices', signal)

export const getPrecoolPlans = (signal: AbortSignal) => getJson<PrecoolPlan[]>('/api/precool', signal)

export const getOpenTasks = (signal: AbortSignal) => getJson<Task[]>('/api/tasks?status=open', signal)

export const getWeather = (signal: AbortSignal) => getJson<Weather>('/api/weather', signal)

/** `mqtt`: backend cihazların bağlı olduğu broker'a ulaşabiliyor mu. */
export const getHealth = (signal: AbortSignal) => getJson<{ mqtt: boolean | null }>('/api/health', signal)

export async function setLight(roomId: string, on: boolean): Promise<void> {
  const body: components['schemas']['LightState'] = { on }
  const response = await fetch(`/api/rooms/${encodeURIComponent(roomId)}/light`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!response.ok) {
    // Sunucu nedenini Türkçe yazar (örn. cihazlara ulaşılamıyor).
    const reason = (await response.json().catch(() => null)) as { detail?: unknown } | null
    throw new Error(
      typeof reason?.detail === 'string' ? `${serverError(reason.detail)}.` : t(`Işık komutu gönderilemedi (HTTP ${response.status}).`, `The light command could not be sent (HTTP ${response.status}).`),
    )
  }
}

export async function sendFrame(roomId: string, image: Blob, signal: AbortSignal): Promise<FrameResult> {
  const form = new FormData()
  form.append('room_id', roomId)
  form.append('image', image, 'kare.jpg')
  const response = await fetch('/frame', { method: 'POST', body: form, signal })
  if (!response.ok) throw new Error(t(`Sayım servisi yanıt vermedi (HTTP ${response.status}).`, `The counting service did not respond (HTTP ${response.status}).`))
  return response.json()
}
