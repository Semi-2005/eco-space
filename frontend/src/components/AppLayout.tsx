import { useEffect } from 'react'
import { Link, NavLink, Outlet } from 'react-router'
import Icon from './Icon'
import { BOLT, DOOR, PLUG, ROOMS, SLIDERS } from './icons'
import LangToggle from './LangToggle'
import PageTransition from './PageTransition'
import SlidingHighlight from './SlidingHighlight'
import Splash from './Splash'
import StatusInfo from './StatusInfo'
import ThemeToggle from './ThemeToggle'
import { t } from '../i18n'
import { usePolling } from '../hooks/usePolling'
import { currentVenue, fetchVenue, switchVenue } from '../venue'

const links = [
  { to: '/', label: t('Sınıflar', 'Rooms', 'Odalar'), icon: ROOMS },
  { to: '/bos-siniflar', label: t('Boş sınıflar', 'Free rooms', 'Boş odalar'), icon: DOOR },
  { to: '/enerji', label: t('Enerji', 'Energy'), icon: BOLT },
  { to: '/cihazlar', label: t('Cihazlar', 'Devices'), icon: PLUG },
  { to: '/yonetim', label: t('Yönetim', 'Admin'), icon: SLIDERS },
]

// Sınıf detayı menüde yok; Sınıflar sayfasının sağında sayılır.
const order = ['/', '/siniflar', ...links.slice(1).map(({ to }) => to)]

const VENUE_POLL_MS = 10_000

export default function AppLayout() {
  // Kullanım yeri başka bir bilgisayardan değiştirilirse açık panel de yeni dile geçer.
  const { data: venue } = usePolling(fetchVenue, VENUE_POLL_MS)
  useEffect(() => {
    if (venue && venue !== currentVenue()) switchVenue(venue)
  }, [venue])

  return (
    <>
      <Splash />
      <header className="topbar">
        <Link to="/" className="brand">
          <img src="/favicon.svg" alt="" width="28" height="28" />
          <span>EcoSpace</span>
        </Link>
        <nav className="nav" aria-label={t('Ana menü', 'Main menu')}>
          <SlidingHighlight />
          {links.map(({ to, label, icon }) => (
            <NavLink key={to} to={to} end={to === '/'}>
              <Icon size={18}>{icon}</Icon>
              {label}
            </NavLink>
          ))}
        </nav>
        <StatusInfo />
        <LangToggle />
        <ThemeToggle />
      </header>
      <main className="content">
        <PageTransition order={order}>
          <Outlet />
        </PageTransition>
      </main>
    </>
  )
}
