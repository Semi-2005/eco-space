import { Link, NavLink, Outlet } from 'react-router'
import StatusInfo from './StatusInfo'
import ThemeToggle from './ThemeToggle'

const links = [
  { to: '/', label: 'Sınıflar' },
  { to: '/bos-siniflar', label: 'Boş sınıflar' },
  { to: '/enerji', label: 'Enerji' },
  { to: '/cihazlar', label: 'Cihazlar' },
  { to: '/yonetim', label: 'Yönetim' },
]

export default function AppLayout() {
  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand">
          <img src="/favicon.svg" alt="" width="28" height="28" />
          EcoSpace
        </Link>
        <nav className="nav" aria-label="Ana menü">
          {links.map(({ to, label }) => (
            <NavLink key={to} to={to} end={to === '/'}>
              {label}
            </NavLink>
          ))}
        </nav>
        <StatusInfo />
        <ThemeToggle />
      </header>
      <main className="content">
        <Outlet />
      </main>
    </>
  )
}
