import type { components } from './schema'

export type Room = components['schemas']['RoomOut']

/** Vision yanıtı (docs/contracts.md, 1). */
export type FrameResult = { count: number; raw: number }

export async function getRooms(signal: AbortSignal): Promise<Room[]> {
  const response = await fetch('/api/rooms', { signal })
  if (!response.ok) throw new Error(`Sunucu yanıt vermedi (HTTP ${response.status}).`)
  return response.json()
}

export async function setLight(roomId: string, on: boolean): Promise<void> {
  const body: components['schemas']['LightState'] = { on }
  const response = await fetch(`/api/rooms/${encodeURIComponent(roomId)}/light`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!response.ok) throw new Error(`Işık komutu gönderilemedi (HTTP ${response.status}).`)
}

export async function sendFrame(roomId: string, image: Blob, signal: AbortSignal): Promise<FrameResult> {
  const form = new FormData()
  form.append('room_id', roomId)
  form.append('image', image, 'kare.jpg')
  const response = await fetch('/frame', { method: 'POST', body: form, signal })
  if (!response.ok) throw new Error(`Sayım servisi yanıt vermedi (HTTP ${response.status}).`)
  return response.json()
}
