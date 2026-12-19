export type Lang = 'tr' | 'en'

const STORAGE_KEY = 'ecospace-lang'

function savedLang(): Lang {
  try {
    return localStorage.getItem(STORAGE_KEY) === 'en' ? 'en' : 'tr'
  } catch {
    return 'tr'
  }
}

/** Arayüzün dili. Sayfa açılırken bir kez okunur; değişince sayfa yenilenir (chooseLang). */
export const lang = savedLang()
export const locale = lang === 'en' ? 'en-GB' : 'tr-TR'
document.documentElement.lang = lang

/**
 * Metnin iki dildeki hâli yan yana yazılır: `t('Işık', 'Light')`. Ekranda görünen her yeni metin
 * böyle eklenmeli. Sunucudan gelen Türkçe metinler için: i18n-server.ts.
 */
export const t = <T>(tr: T, en: T): T => (lang === 'en' ? en : tr)

export function chooseLang(next: Lang) {
  try {
    localStorage.setItem(STORAGE_KEY, next)
  } catch {
    return // depolama kapalıysa seçim yenilemeden sonra kaybolur, boşuna yenileme
  }
  window.location.reload()
}
