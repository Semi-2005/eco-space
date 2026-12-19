import { chooseLang, lang, t } from '../i18n'

/** Türkçe ve İngilizce arasında geçiş; düğmede geçilecek dil yazar. */
export default function LangToggle() {
  const next = lang === 'en' ? 'tr' : 'en'
  const label = t('Switch to English', 'Türkçeye geç')
  return (
    <button type="button" className="icon-button lang" lang={next} aria-label={label} title={label} onClick={() => chooseLang(next)}>
      {next.toUpperCase()}
    </button>
  )
}
