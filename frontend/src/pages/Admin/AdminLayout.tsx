import { NavLink, Outlet } from 'react-router'

const links = [
  { to: '/yonetim', label: 'Kurallar' },
  { to: '/yonetim/siniflar', label: 'Sınıflar ve cihazlar' },
  { to: '/yonetim/program', label: 'Ders programı' },
  { to: '/yonetim/on-sogutma', label: 'Ön soğutma' },
  { to: '/yonetim/enerji', label: 'Enerji varsayımları' },
]

export default function AdminLayout() {
  return (
    <>
      <nav className="nav subnav" aria-label="Yönetim menüsü">
        {links.map(({ to, label }) => (
          <NavLink key={to} to={to} end={to === '/yonetim'}>
            {label}
          </NavLink>
        ))}
      </nav>
      <Outlet />
    </>
  )
}
