import { currentVenue } from './venue'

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

export const office = currentVenue() === 'office'

/**
 * Metnin iki dildeki hâli yan yana yazılır: `t('Işık', 'Light')`. Ekranda görünen her yeni metin
 * böyle eklenmeli. Okula özgü metnin ofisteki hâli de eklenir: `t('Sınıf', 'Room', 'Oda')`;
 * İngilizcesi de değişiyorsa dördüncü olarak: `t('Ders', 'Lesson', 'Toplantı', 'Meeting')`.
 * Sunucudan gelen Türkçe metinler için: i18n-server.ts.
 */
export const t = <T>(tr: T, en: T, officeTr: T = tr, officeEn: T = en): T =>
  lang === 'en' ? (office ? officeEn : en) : office ? officeTr : tr

export function chooseLang(next: Lang) {
  try {
    localStorage.setItem(STORAGE_KEY, next)
  } catch {
    return // depolama kapalıysa seçim yenilemeden sonra kaybolur, boşuna yenileme
  }
  window.location.reload()
}
