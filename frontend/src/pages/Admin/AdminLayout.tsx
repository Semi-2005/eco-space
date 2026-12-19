import { Fragment, useEffect, useState } from 'react'
import { NavLink, Outlet } from 'react-router'
import { checkToken, getToken, LOGOUT_EVENT, logout } from '../../api/admin'
import Icon from '../../components/Icon'
import { BOLT, CALENDAR, CHART, DOOR, EXAM, SLIDERS, THERMOMETER } from '../../components/icons'
import PageTransition from '../../components/PageTransition'
import SlidingHighlight from '../../components/SlidingHighlight'
import Login from './Login'
import { t } from '../../i18n'

const groups = [
  {
    title: t('Sistem', 'System'),
    links: [
      { to: '/yonetim', label: t('Kurallar', 'Rules'), icon: SLIDERS },
      { to: '/yonetim/on-sogutma', label: t('Ön soğutma', 'Pre-cooling'), icon: THERMOMETER },
      { to: '/yonetim/enerji', label: t('Enerji varsayımları', 'Energy assumptions'), icon: BOLT },
    ],
  },
  {
    title: t('Okul', 'School', 'Ofis', 'Office'),
    links: [
      { to: '/yonetim/siniflar', label: t('Sınıflar ve cihazlar', 'Rooms and devices', 'Odalar ve cihazlar'), icon: DOOR },
      { to: '/yonetim/program', label: t('Ders programı', 'Schedule', 'Toplantı takvimi', 'Meetings'), icon: CALENDAR },
      { to: '/yonetim/sinavlar', label: t('Sınav takvimi', 'Exam calendar', 'Önemli toplantılar', 'Key meetings'), icon: EXAM },
    ],
  },
  {
    title: t('Sonuç', 'Results'),
    links: [{ to: '/yonetim/rapor', label: t('Haftalık rapor', 'Weekly report'), icon: CHART }],
  },
]

const order = groups.flatMap(({ links }) => links.map(({ to }) => to))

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
    <div className="admin">
      <div className="admin-side">
        <nav className="nav subnav" aria-label={t('Yönetim menüsü', 'Admin menu')}>
          <SlidingHighlight />
          {/* Bağlantılar menünün doğrudan çocuğu: kayan vurgu yerini menüye göre ölçer. */}
          {groups.map(({ title, links }) => (
            <Fragment key={title}>
              <span className="subnav-title">{title}</span>
              {links.map(({ to, label, icon }) => (
                <NavLink key={to} to={to} end={to === '/yonetim'}>
                  <Icon size={18}>{icon}</Icon>
                  {label}
                </NavLink>
              ))}
            </Fragment>
          ))}
        </nav>
        <button type="button" className="button secondary inline" onClick={() => logout()}>
          {t('Çıkış', 'Log out')}
        </button>
      </div>
      <PageTransition order={order}>
        <Outlet />
      </PageTransition>
    </div>
  )
}
