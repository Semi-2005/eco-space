import { useEffect, useState } from 'react'
import { t } from '../i18n'

const SEEN_KEY = 'ecospace-splash'

function shouldShow() {
  try {
    if (sessionStorage.getItem(SEEN_KEY)) return false
  } catch {
    return false // her yenilemede çıkmasındansa hiç çıkmasın
  }
  return !window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

/**
 * Açılış ekranı: logodaki sınıfın lambası yanar, ad belirir, panel açılır. Sekme başına bir kez;
 * tıklama ya da tuşla geçilir. Panel arkada çoktan yüklenmeye başlar, açılışı geciktirmez.
 */
export default function Splash() {
  const [visible, setVisible] = useState(shouldShow)

  useEffect(() => {
    if (!visible) return
    sessionStorage.setItem(SEEN_KEY, '1')
    const close = () => setVisible(false)
    window.addEventListener('keydown', close)
    return () => window.removeEventListener('keydown', close)
  }, [visible])

  if (!visible) return null
  return (
    <div
      className="splash"
      aria-hidden="true"
      onClick={() => setVisible(false)}
      // İçteki animasyonların bitişi de buraya gelir; yalnızca ekranın kendi kapanışı sayılır.
      onAnimationEnd={(event) => event.target === event.currentTarget && setVisible(false)}
    >
      {/* public/favicon.svg ile aynı çizim; lambası yanabilsin diye burada parçalı. */}
      <svg viewBox="0 0 32 32" width="120" height="120">
        <rect width="32" height="32" rx="6" fill="#0b6b4b" />
        <rect className="splash-room" x="6" y="6" width="20" height="20" rx="1.5" />
        <path className="splash-beam" d="M11 12H21L25 26H7Z" />
        <rect className="splash-lamp" x="11" y="9" width="10" height="3" rx="1.5" />
        <path d="M6 19h20v5.5a1.5 1.5 0 0 1-1.5 1.5h-17A1.5 1.5 0 0 1 6 24.5z" fill="#0b6b4b" fillOpacity=".35" />
      </svg>
      <p className="splash-name">EcoSpace</p>
      <p className="splash-tagline">{t('Boşa enerji harcatmaz', 'No energy wasted')}</p>
    </div>
  )
}
