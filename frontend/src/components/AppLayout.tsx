import { NavLink, Outlet } from 'react-router'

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
        <span className="brand">EcoSpace</span>
        <nav className="nav" aria-label="Ana menü">
          {links.map(({ to, label }) => (
            <NavLink key={to} to={to} end={to === '/'}>
              {label}
            </NavLink>
          ))}
        </nav>
      </header>
      <main className="content">
        <Outlet />
      </main>
    </>
  )
}
