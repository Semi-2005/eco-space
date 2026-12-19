export type Theme = 'light' | 'dark'

// index.html içindeki betik aynı anahtarı okur; sayfa yanlış temayla açılıp yanıp sönmesin diye React'ten önce çalışır.
const STORAGE_KEY = 'ecospace-theme'
const system = window.matchMedia('(prefers-color-scheme: dark)')

export function currentTheme(): Theme {
  return document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light'
}

/** Kullanıcının seçimi: uygulanır ve sonraki açılışlar için hatırlanır. */
export function chooseTheme(theme: Theme) {
  document.documentElement.dataset.theme = theme
  try {
    localStorage.setItem(STORAGE_KEY, theme)
  } catch {
    // Depolama kapalıysa seçim yalnızca bu sayfa açıkken geçerli olur.
  }
}

/** Kullanıcı seçim yapmadıysa cihazın teması değiştikçe ona uyar. Dinlemeyi bırakan fonksiyonu döndürür. */
export function followSystemTheme(onChange: (theme: Theme) => void) {
  const update = () => {
    let chosen: string | null = null
    try {
      chosen = localStorage.getItem(STORAGE_KEY)
    } catch {
      // Seçim okunamıyorsa cihazın teması geçerli.
    }
    if (chosen) return
    document.documentElement.dataset.theme = system.matches ? 'dark' : 'light'
    onChange(currentTheme())
  }
  system.addEventListener('change', update)
  return () => system.removeEventListener('change', update)
}
