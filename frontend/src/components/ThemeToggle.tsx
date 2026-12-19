import { useEffect, useState } from 'react'
import { chooseTheme, currentTheme, followSystemTheme } from '../theme'
import Icon from './Icon'
import { t } from '../i18n'

/** Açık ve koyu tema arasında geçiş; simge, basınca geçilecek temayı gösterir. */
export default function ThemeToggle() {
  const [theme, setTheme] = useState(currentTheme)
  const next = theme === 'dark' ? 'light' : 'dark'
  const label = next === 'dark' ? t('Koyu temaya geç', 'Switch to dark theme') : t('Açık temaya geç', 'Switch to light theme')

  useEffect(() => followSystemTheme(setTheme), [])

  return (
    <button
      type="button"
      className="icon-button"
      aria-label={label}
      title={label}
      onClick={() => {
        chooseTheme(next)
        setTheme(next)
      }}
    >
      <Icon>
        {next === 'dark' ? (
          <path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5Z" />
        ) : (
          <>
            <circle cx="12" cy="12" r="4" />
            <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
          </>
        )}
      </Icon>
    </button>
  )
}
