export type Venue = 'school' | 'office'

const STORAGE_KEY = 'ecospace-venue'
const TIMEOUT_MS = 1500

function remembered(): Venue {
  try {
    return localStorage.getItem(STORAGE_KEY) === 'office' ? 'office' : 'school'
  } catch {
    return 'school'
  }
}

let current = remembered()

/** Panelin şu an konuştuğu yer dili; metinler sayfa açılırken buna göre seçilir (i18n.ts). */
export const currentVenue = () => current

function remember(venue: Venue) {
  current = venue
  try {
    localStorage.setItem(STORAGE_KEY, venue)
  } catch {
    // Hatırlanamazsa her açılışta sunucudan öğrenilir.
  }
}

export async function fetchVenue(signal: AbortSignal): Promise<Venue> {
  const response = await fetch('/api/venue', { signal })
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
  return ((await response.json()) as { venue: Venue }).venue
}

/** Metinler yüklenmeden önce çağrılır (main.tsx). Sunucu yanıt vermezse son bilinen yer kullanılır. */
export async function loadVenue() {
  try {
    remember(await fetchVenue(AbortSignal.timeout(TIMEOUT_MS)))
  } catch {
    // Sunucu kapalıyken de panel açılsın.
  }
}

/** Yer değişti: metinler baştan seçilsin diye sayfa yenilenir. */
export function switchVenue(venue: Venue) {
  remember(venue)
  window.location.reload()
}
