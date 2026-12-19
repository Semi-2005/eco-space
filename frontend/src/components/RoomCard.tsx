import type { ReactNode } from 'react'
import type { Room } from '../api/client'
import { formatMoment, formatNumber } from '../format'
import CardLink from './CardLink'
import Icon from './Icon'
import { FLAME, SNOWFLAKE } from './icons'
import LightSwitch from './LightSwitch'
import { t } from '../i18n'

function acText(ac: NonNullable<Room['ac']>) {
  if (!ac.on) return t('Kapalı', 'Off')
  const details = [
    ac.target_c != null && `${formatNumber(ac.target_c)} °C`,
    ac.tier != null && t(`kademe ${ac.tier}`, `level ${ac.tier}`),
  ].filter(Boolean)
  return details.length > 0 ? details.join(', ') : t('Açık', 'On')
}

type Air = 'heating' | 'cooling'

const AC_MODES: Record<NonNullable<Room['ac_mode']>, { air: Air; label: string; icon: ReactNode }> = {
  ısıtma: { air: 'heating', label: t('Isıtıyor', 'Heating'), icon: FLAME },
  soğutma: { air: 'cooling', label: t('Soğutuyor', 'Cooling'), icon: SNOWFLAKE },
}

function StatusRow({ label, on, text }: { label: string; on?: boolean; text: string }) {
  return (
    <div className="device">
      <dt>{label}</dt>
      <dd className={on ? 'on' : undefined}>{text}</dd>
    </div>
  )
}

/**
 * Sınıfın kendisi gibi görünür: ışık açıkken aydınlık ve tavan lambası yanık, kapalıyken
 * karanlık. Çalışan klima havasını da gösterir: ısıtırken yükselen sıcak, soğuturken inen soğuk dalga.
 * Hepsi yazıyla da yazar. `linked`: tıklanınca sınıf detayını açar (detay sayfasının kendisinde kapalı).
 */
export default function RoomCard({ room, linked = true }: { room: Room; linked?: boolean }) {
  const { count, capacity, light, ac } = room
  const known = count !== null
  const lighting = light ? (light.on ? 'lit' : 'dark') : ''
  const mode = room.ac_mode && AC_MODES[room.ac_mode]

  return (
    <article className={`room ${lighting} ${mode ? mode.air : ''} ${linked ? 'clickable' : ''}`}>
      {mode && <span className="air" aria-hidden="true" />}
      <header className="card-head">
        <h2>
          {linked ? <CardLink to={`/siniflar/${encodeURIComponent(room.id)}`}>{room.name}</CardLink> : room.name}
        </h2>
        {!room.has_iot && <span className="badge">{t('IoT yok', 'No IoT')}</span>}
        {mode && (
          <span className="air-badge">
            <Icon size={16}>{mode.icon}</Icon>
            {mode.label}
          </span>
        )}
      </header>

      <p className="count">
        {known ? (
          <>
            <strong>{count}</strong> / {capacity} {t('kişi', 'people')}
          </>
        ) : (
          <>
            <strong className="unknown">{t('Bilinmiyor', 'Unknown')}</strong> {t(`${capacity} kişilik`, `seats ${capacity}`)}
          </>
        )}
      </p>
      <div className="bar" aria-hidden="true">
        <span style={{ width: `${known && capacity > 0 ? Math.min(100, (count / capacity) * 100) : 0}%` }} />
      </div>
      <p className="muted-text">{room.count_ts ? t(`Son sayım ${formatMoment(room.count_ts)}`, `Last count ${formatMoment(room.count_ts)}`) : t('Henüz sayım gelmedi', 'No count yet')}</p>

      {room.has_iot ? (
        <dl className="devices">
          {light ? <LightSwitch room={room} on={light.on} /> : <StatusRow label={t('Işık', 'Light')} text={t('Bilgi yok', 'No data')} />}
          <StatusRow label={t('Klima', 'AC')} on={ac?.on} text={ac ? acText(ac) : t('Bilgi yok', 'No data')} />
        </dl>
      ) : (
        <p className="devices muted-text">{t('Işığı ve klimayı görevli kapatır.', 'Staff turn off the light and the AC.')}</p>
      )}
    </article>
  )
}
