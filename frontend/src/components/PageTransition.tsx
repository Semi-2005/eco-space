import { useState, type ReactNode } from 'react'
import { useLocation } from 'react-router'

const isUnder = (section: string, path: string) => path === section || (section !== '/' && path.startsWith(`${section}/`))

/**
 * Sayfa değişince içeriği yumuşakça getirir: menüde sağdaki sayfa sağdan, soldaki soldan gelir.
 * `order` sayfaların menüdeki sırasıdır. Aynı bölümün içindeki geçişler (yönetim sayfaları) içeriği
 * yeniden kurmaz; onların kendi geçişi vardır.
 */
export default function PageTransition({ order, children }: { order: string[]; children: ReactNode }) {
  const { pathname } = useLocation()
  // En uzun eşleşen: "/yonetim/rapor" için "/yonetim" değil "/yonetim/rapor".
  const section = order.filter((path) => isUnder(path, pathname)).sort((a, b) => b.length - a.length)[0] ?? pathname
  const [page, setPage] = useState({ section, from: '' })
  if (page.section !== section) {
    setPage({ section, from: order.indexOf(section) < order.indexOf(page.section) ? 'from-left' : 'from-right' })
  }

  return (
    <div key={page.section} className={`page ${page.from}`}>
      {children}
    </div>
  )
}
