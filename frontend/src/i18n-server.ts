import type { Energy, Task } from './api/client'
import type { Setting } from './api/admin'
import { formatNumber } from './format'
import { lang, office } from './i18n'

// Sunucu Türkçe yazar (Telegram ve günlükler de aynı metinleri kullanır); İngilizce arayüz için
// karşılıkları burada. Sunucuya yeni bir metin eklenince buraya da eklenmeli, yoksa Türkçe görünür.

/** backend: app/settings_catalog.py açıklamaları */
const SETTINGS: Record<string, string> = {
  light_off_after_min: 'The light is turned off once the room has been empty for this many minutes without a break',
  ac_off_after_min: 'The AC is turned off once the room has been empty for this many minutes without a break',
  task_after_min: 'In a room without IoT, staff get a task to turn off the light and AC after this many empty minutes',
  occupancy_stale_sec: "If no count arrives for this many seconds, the number of people is treated as 'unknown'",
  alert_camera_min: 'The admin is alerted if a room that was being counted sends no count for this many minutes',
  alert_task_min: 'The admin is alerted if a staff task is not done within this many minutes',
  precool_base_min: 'Base pre-cooling time, minutes',
  precool_hot_above_c: 'Extra cooling time is added when it is warmer than this outside, °C',
  precool_cold_below_c: 'Extra heating time is added when it is colder than this outside, °C',
  precool_temp_step_c: 'Every step of this many degrees past the threshold (including a started one) adds time, °C',
  precool_temp_step_min: 'Time added by each temperature step, minutes',
  precool_occupancy_max_min: 'Time added when the room is expected to be full, minutes (proportional to occupancy)',
  precool_max_min: 'Upper limit of the pre-cooling time (before the exam multiplier), minutes',
  precool_exam_multiplier: 'For exams the time is multiplied by this and the AC runs one level stronger',
  weather_override_c: 'Outside temperature entered by hand for the demo, °C; if empty, the Open-Meteo forecast is used',
  energy_price_tl_per_kwh: 'Electricity unit price, TL/kWh (placeholder)',
  energy_co2_kg_per_kwh: 'Grid emission factor, kg CO₂/kWh (placeholder)',
  energy_baseline_off_hour:
    'The latest hour a device left on would have been turned off without the system (Istanbul); prevented time ends at this hour',
}

/** Türkçe açıklamanın ofisteki hâlini sunucu verir; İngilizcede yalnızca bu ikisi değişir. */
const OFFICE_SETTINGS: Record<string, string> = {
  precool_max_min: 'Upper limit of the pre-cooling time (before the key meeting multiplier), minutes',
  precool_exam_multiplier: 'For key meetings the time is multiplied by this and the AC runs one level stronger',
}

export const settingDescription = (setting: Setting | undefined) =>
  (lang === 'en' && setting && ((office && OFFICE_SETTINGS[setting.key]) || SETTINGS[setting.key])) || setting?.description

/** Sunucunun hata metinleri; `$1` değişen kısımdır. */
const ERRORS: [RegExp, string][] = [
  [/^Yönetici girişi gerekli$/, 'Admin login required'],
  [/^Yönetici şifresi ayarlanmamış: .*$/, 'The admin password is not set: write ADMIN_PASSWORD in the .env file'],
  [/^Şifre yanlış$/, 'Wrong password'],
  [/^Cihaz bulunamadı$/, 'Device not found'],
  [/^Sınıf bulunamadı$/, 'Room not found'],
  [/^Ders bulunamadı$/, 'Lesson not found'],
  [/^Görev bulunamadı$/, 'Task not found'],
  [/^Sınıf kayıtlı değil: (.*)$/, 'Room is not registered: $1'],
  [/^Bu kodla bir sınıf zaten var: (.*)$/, 'A room with this code already exists: $1'],
  [/^Bu sınıfta uzaktan yönetilen ışık yok$/, 'This room has no remotely controlled light'],
  [/^Cihazlara ulaşılamıyor \(MQTT bağlı değil\)$/, 'Devices cannot be reached (MQTT is not connected)'],
  [/^Alanlar null olamaz;.*$/, 'Fields cannot be null; leave out the ones you do not want to change'],
  [/^ends_at, starts_at'ten sonra olmalı$/, 'The end must be after the start'],
  [/^bilinmeyen ayar$/, 'unknown setting'],
  [/^en az bir kademe olmalı$/, 'there must be at least one level'],
  [/^ilk kademe %0'dan başlamalı$/, 'the first level must start at 0%'],
  [/^kademeler doluluk yüzdesine göre.*$/, 'levels must be in increasing order of occupancy, and no percentage may be used twice'],
  [/^en az (\S+) olmalı$/, 'must be at least $1'],
  [/^en fazla (\S+) olmalı$/, 'must be at most $1'],
  [/^(\S+) değerinden büyük olmalı$/, 'must be greater than $1'],
  [/^(\S+) değerinden küçük olmalı$/, 'must be less than $1'],
  [/^sayı olmalı$/, 'must be a number'],
  [/^tam sayı olmalı$/, 'must be a whole number'],
  [/^sonlu bir sayı olmalı$/, 'must be a finite number'],
  [/^eksik$/, 'missing'],
  [/^liste olmalı$/, 'must be a list'],
  [/^nesne olmalı$/, 'must be an object'],
]

function translateError(text: string): string | undefined {
  const match = ERRORS.find(([pattern]) => pattern.test(text))
  return match && text.replace(match[0], match[1])
}

/** Sunucu hataları okul diliyle yazar; ofiste kelime değişir. */
const inOffice = (text: string) =>
  text
    .replace(/^Sınıf/, 'Oda')
    .replace(/^Ders/, 'Toplantı')
    .replace('bir sınıf', 'bir oda')
    .replace('Bu sınıfta', 'Bu odada')
    .replace('Lesson', 'Meeting')

export function serverError(text: string): string {
  return office ? inOffice(translate(text)) : translate(text)
}

function translate(text: string): string {
  if (lang !== 'en') return text
  const whole = translateError(text)
  if (whole) return whole
  // Birden çok hata "; " ile, iç içe değerler alan adıyla gelir: "0.target_c: en az 10 olmalı"
  return text
    .split('; ')
    .map((part) => {
      const [, field = '', message = part] = /^([\w.]+: )?(.*)$/.exec(part) ?? []
      return field + (translateError(message) ?? message)
    })
    .join('; ')
}

export function taskMessage({ message }: Task): string {
  if (lang !== 'en') return message
  return message.replace(
    /^(.+) ([\d.,]+) (dakika|saniye)d[ıi]r boş\. Işık ve klima açıksa kapatın\.$/,
    (_, room: string, count: string, unit: string) =>
      `${room} has been empty for ${count} ${unit === 'saniye' ? 'seconds' : 'minutes'}. Turn off the light and the AC if they are on.`,
  )
}

/** Enerji hesabının varsayımları (backend: app/api/energy.py içindeki metnin karşılığı). */
export function assumptionsText({ assumptions, has_demo_data }: Energy): string {
  if (lang !== 'en') return assumptions.text
  const hour = `${String(assumptions.baseline_off_hour).padStart(2, '0')}:00`
  const text =
    `When the system turns off a device in an empty room, we assume it would otherwise have stayed on until someone used it again, or until ${hour} (Istanbul) at the latest. ` +
    `kWh = prevented time × device power; TL = kWh × ${formatNumber(assumptions.price_tl_per_kwh, 4)} TL/kWh; ` +
    `CO₂ = kWh × ${formatNumber(assumptions.co2_kg_per_kwh, 4)} kg/kWh. Devices turned off by hand and rooms without IoT are not included.`
  return has_demo_data ? `${text} Some records in this period are sample data generated for the demo, not real measurements.` : text
}
