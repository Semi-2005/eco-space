import { useEffect, useState } from 'react'
import { NavLink, Outlet } from 'react-router'
import { checkToken, getToken, LOGOUT_EVENT, logout } from '../../api/admin'
import PageTransition from '../../components/PageTransition'
import SlidingHighlight from '../../components/SlidingHighlight'
import Login from './Login'
import { t } from '../../i18n'

// Menü tek satıra sığsın diye adlar kısa; sayfa başlıkları uzun hâliyle durur.
const links = [
  { to: '/yonetim', label: t('Kurallar', 'Rules') },
  { to: '/yonetim/siniflar', label: t('Sınıf ve cihaz', 'Rooms and devices') },
  { to: '/yonetim/program', label: t('Program', 'Schedule') },
  { to: '/yonetim/sinavlar', label: t('Sınavlar', 'Exams') },
  { to: '/yonetim/on-sogutma', label: t('Ön soğutma', 'Pre-cooling') },
  { to: '/yonetim/enerji', label: t('Enerji', 'Energy') },
  { to: '/yonetim/rapor', label: t('Rapor', 'Report') },
]

const order = links.map(({ to }) => to)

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

  if (auth === 'checking') return <div className="placeholder">{t('Yükleniyor…', 'Loading…')}</div>
  if (auth === 'out') return <Login expired={expired} onSuccess={() => setAuth('in')} />

  return (
    <>
      <div className="subnav-row">
        <nav className="nav subnav" aria-label={t('Yönetim menüsü', 'Admin menu')}>
          <SlidingHighlight />
          {links.map(({ to, label }) => (
            <NavLink key={to} to={to} end={to === '/yonetim'}>
              {label}
            </NavLink>
          ))}
        </nav>
        <button type="button" className="button secondary inline" onClick={() => logout()}>
          {t('Çıkış', 'Log out')}
        </button>
      </div>
      <PageTransition order={order}>
        <Outlet />
      </PageTransition>
    </>
  )
}
