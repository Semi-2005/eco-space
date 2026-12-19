import type { components } from './schema'
import { serverError } from '../i18n-server'
import { t } from '../i18n'

type Schemas = components['schemas']

export type Setting = Schemas['SettingOut']
export type Lesson = Schemas['ScheduleOut']
export type LessonIn = Schemas['ScheduleIn']
export type LessonUpdate = Schemas['ScheduleUpdate']
export type RoomInfo = Schemas['RoomInfo']
export type RoomIn = Schemas['RoomIn']
export type RoomUpdate = Schemas['RoomUpdate']
export type Device = Schemas['DeviceOut']
export type WeeklyReport = Schemas['ReportOut']

/** `ac_tiers` ayarının bir elemanı (backend: app/settings_catalog.py, TierBand). */
export type TierBand = { min_pct: number; tier: number; target_c: number }

const TOKEN_KEY = 'smartclass-admin-token'
/** Anahtar geçersizleşince (süre doldu, şifre değişti) yönetim sayfaları giriş ekranına döner. */
export const LOGOUT_EVENT = 'smartclass-admin-logout'

// Sekme kapanınca giriş de biter; anahtar başka sekmelere ve diske kalıcı yazılmaz.
export const getToken = () => sessionStorage.getItem(TOKEN_KEY)

/** `expired`: anahtar sunucu tarafından reddedildi (kullanıcı kendisi çıkmadı). */
export function logout(expired = false) {
  sessionStorage.removeItem(TOKEN_KEY)
  window.dispatchEvent(new CustomEvent(LOGOUT_EVENT, { detail: { expired } }))
}

/** Sunucunun döndürdüğü hata. `fields`: ayar anahtarı → Türkçe hata (PATCH /api/settings). */
export class ApiError extends Error {
  status: number
  fields: Record<string, string>

  constructor(message: string, status: number, fields: Record<string, string> = {}) {
    super(message)
    this.status = status
    this.fields = fields
  }
}

type Detail = string | { errors?: Record<string, string> } | { loc: (string | number)[]; msg: string }[]

function describe(status: number, detail: Detail | undefined): ApiError {
  // Sunucu kapalıyken yanıtı aradaki vekil (Vite) verir.
  if (status === 502 || status === 504) return new ApiError(t('Sunucuya bağlanılamıyor.', 'Cannot connect to the server.'), status)
  if (typeof detail === 'string') return new ApiError(serverError(detail), status)
  if (Array.isArray(detail)) {
    // FastAPI doğrulama hatası: alan adıyla birlikte göster.
    const text = detail.map((item) => `${item.loc.slice(1).join('.')}: ${item.msg}`).join('; ')
    return new ApiError(t(`Geçersiz değer: ${text}`, `Invalid value: ${text}`), status)
  }
  if (detail?.errors) {
    const fields = Object.fromEntries(Object.entries(detail.errors).map(([key, text]) => [key, serverError(text)]))
    return new ApiError(t('Bazı değerler geçersiz.', 'Some values are invalid.'), status, fields)
  }
  return new ApiError(t(`Sunucu isteği kabul etmedi (HTTP ${status}).`, `The server rejected the request (HTTP ${status}).`), status)
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  const token = getToken()
  if (token) headers.set('Authorization', `Bearer ${token}`)
  if (init.body) headers.set('Content-Type', 'application/json')

  let response: Response
  try {
    response = await fetch(path, { ...init, headers })
  } catch {
    throw new ApiError(t('Sunucuya bağlanılamıyor.', 'Cannot connect to the server.'), 0)
  }
  if (response.status === 401 && path !== '/api/auth/login') {
    logout(true)
    throw new ApiError(t('Oturumun süresi doldu, yeniden giriş yapın.', 'Your session has expired, please log in again.'), 401)
  }
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as { detail?: Detail } | null
    throw describe(response.status, body?.detail)
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

const json = (method: string, body: unknown): RequestInit => ({ method, body: JSON.stringify(body) })

export async function login(password: string): Promise<void> {
  const result = await request<Schemas['LoginOut']>('/api/auth/login', json('POST', { password }))
  sessionStorage.setItem(TOKEN_KEY, result.token)
}

/** Kayıtlı anahtar hâlâ geçerli mi. Sunucuya ulaşılamıyorsa geçerli sayılır; sayfa bağlantı hatasını kendi gösterir. */
export async function checkToken(): Promise<boolean> {
  if (!getToken()) return false
  try {
    await request<void>('/api/auth/check')
    return true
  } catch (cause) {
    return !(cause instanceof ApiError && cause.status === 401)
  }
}

export const getSettings = () => request<Setting[]>('/api/settings')
export const updateSettings = (changes: Record<string, unknown>) =>
  request<Setting[]>('/api/settings', json('PATCH', changes))

export const getSchedule = () => request<Lesson[]>('/api/schedule')
export const createLesson = (lesson: LessonIn) => request<Lesson>('/api/schedule', json('POST', lesson))
export const updateLesson = (id: number, changes: LessonUpdate) =>
  request<Lesson>(`/api/schedule/${id}`, json('PATCH', changes))
export const deleteLesson = (id: number) => request<void>(`/api/schedule/${id}`, { method: 'DELETE' })

export const getRoomList = () => request<RoomInfo[]>('/api/rooms')
export const createRoom = (room: RoomIn) => request<RoomInfo>('/api/rooms', json('POST', room))
export const updateRoom = (id: string, changes: RoomUpdate) =>
  request<RoomInfo>(`/api/rooms/${encodeURIComponent(id)}`, json('PATCH', changes))
export const deleteRoom = (id: string) =>
  request<void>(`/api/rooms/${encodeURIComponent(id)}`, { method: 'DELETE' })

export const getDevices = () => request<Device[]>('/api/devices')
export const updateDevice = (id: number, powerW: number) =>
  request<Device>(`/api/devices/${id}`, json('PATCH', { power_w: powerW }))

export const getWeeklyReport = () => request<WeeklyReport>('/api/reports/weekly')

export const errorText = (cause: unknown) => (cause instanceof Error ? cause.message : t('Beklenmeyen bir hata oluştu.', 'An unexpected error occurred.'))
