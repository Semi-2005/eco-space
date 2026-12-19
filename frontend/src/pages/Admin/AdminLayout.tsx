import { useEffect, useState } from 'react'
import { NavLink, Outlet } from 'react-router'
import { checkToken, getToken, LOGOUT_EVENT, logout } from '../../api/admin'
import Login from './Login'

const links = [
  { to: '/yonetim', label: 'Kurallar' },
  { to: '/yonetim/siniflar', label: 'Sınıflar ve cihazlar' },
  { to: '/yonetim/program', label: 'Ders programı' },
  { to: '/yonetim/sinavlar', label: 'Sınav takvimi' },
  { to: '/yonetim/on-sogutma', label: 'Ön soğutma' },
  { to: '/yonetim/enerji', label: 'Enerji varsayımları' },
  { to: '/yonetim/rapor', label: 'Haftalık rapor' },
]

type Auth = 'checking' | 'in' | 'out'

export default function AdminLayout() {
  const [auth, setAuth] = useState<Auth>(getToken() ? 'checking' : 'out')
  const [expired, setExpired] = useState(false)

  useEffect(() => {
    if (auth === 'checking') void checkToken().then((valid) => setAuth(valid ? 'in' : 'out'))
  }, [auth])

  useEffect(() => {
    const onLogout = (event: Event) => {
      setExpired(Boolean((event as CustomEvent<{ expired: boolean }>).detail?.expired))
      setAuth('out')
    }
    window.addEventListener(LOGOUT_EVENT, onLogout)
    return () => window.removeEventListener(LOGOUT_EVENT, onLogout)
  }, [])

  if (auth === 'checking') return <div className="placeholder">Yükleniyor…</div>
  if (auth === 'out') return <Login expired={expired} onSuccess={() => setAuth('in')} />

  return (
    <>
      <div className="subnav-row">
        <nav className="nav subnav" aria-label="Yönetim menüsü">
          {links.map(({ to, label }) => (
            <NavLink key={to} to={to} end={to === '/yonetim'}>
              {label}
            </NavLink>
          ))}
        </nav>
        <button type="button" className="button secondary inline" onClick={() => logout()}>
          Çıkış
        </button>
      </div>
      <Outlet />
    </>
  )
}
