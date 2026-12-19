import { Link, NavLink, Outlet } from 'react-router'
import Icon from './Icon'
import { BOLT, DOOR, PLUG, ROOMS, SLIDERS } from './icons'
import PageTransition from './PageTransition'
import SlidingHighlight from './SlidingHighlight'
import StatusInfo from './StatusInfo'
import ThemeToggle from './ThemeToggle'

const links = [
  { to: '/', label: 'Sınıflar', icon: ROOMS },
  { to: '/bos-siniflar', label: 'Boş sınıflar', icon: DOOR },
  { to: '/enerji', label: 'Enerji', icon: BOLT },
  { to: '/cihazlar', label: 'Cihazlar', icon: PLUG },
  { to: '/yonetim', label: 'Yönetim', icon: SLIDERS },
]

// Sınıf detayı menüde yok; Sınıflar sayfasının sağında sayılır.
const order = ['/', '/siniflar', ...links.slice(1).map(({ to }) => to)]

export default function AppLayout() {
  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand">
          <img src="/favicon.svg" alt="" width="28" height="28" />
          EcoSpace
        </Link>
        <nav className="nav" aria-label="Ana menü">
          <SlidingHighlight />
          {links.map(({ to, label, icon }) => (
            <NavLink key={to} to={to} end={to === '/'}>
              <Icon size={18}>{icon}</Icon>
              {label}
            </NavLink>
          ))}
        </nav>
        <StatusInfo />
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
