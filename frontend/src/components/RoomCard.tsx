import type { Room } from '../api/client'
import { formatMoment, formatNumber } from '../format'
import { t } from '../i18n'
import CardLink from './CardLink'
import Icon from './Icon'
import { FLAME, SNOWFLAKE } from './icons'
import LightSwitch from './LightSwitch'
import RoomScene from './RoomScene'

const AC_MODES = {
  ısıtma: { air: 'heating', label: t('Isıtıyor', 'Heating'), icon: FLAME },
  soğutma: { air: 'cooling', label: t('Soğutuyor', 'Cooling'), icon: SNOWFLAKE },
}

/** Sınıf adının altındaki satır: klima ne yapıyor. Kademe çizimde, burada yalnızca ekran okuyucu için. */
function AcLine({ room }: { room: Room }) {
  const { ac } = room
  if (!room.has_iot) return <p className="ac-line">{t('IoT yok', 'No IoT')}</p>
  if (!ac) return <p className="ac-line">{t('Klima henüz bağlanmadı', 'AC not connected yet')}</p>
  if (!ac.on) return <p className="ac-line">{t('Klima kapalı', 'AC off')}</p>

  const mode = room.ac_mode && AC_MODES[room.ac_mode]
  return (
    <p className="ac-line on">
      {mode && <Icon size={14}>{mode.icon}</Icon>}
      {mode ? mode.label : t('Klima açık', 'AC on')}
      {ac.target_c != null && `, ${formatNumber(ac.target_c)} °C`}
      {ac.tier != null && <span className="visually-hidden">{t(`, kademe ${ac.tier}`, `, level ${ac.tier}`)}</span>}
    </p>
  )
}

/**
 * Sınıfın kendisi gibi görünür (RoomScene): ışık açıkken lamba yanar ve kart aydınlanır, kapalıyken
 * kararır; çalışan klima ısıtırken turuncu, soğuturken mavi üfler. Hepsi yazıyla da yazar.
 * `linked`: tıklanınca sınıf detayını açar (detay sayfasının kendisinde kapalı).
 */
export default function RoomCard({ room, linked = true }: { room: Room; linked?: boolean }) {
  const { count, capacity, light } = room
  const lighting = light ? (light.on ? 'lit' : 'dark') : ''
  const air = room.ac_mode ? AC_MODES[room.ac_mode].air : ''

  return (
    <article className={`room ${lighting} ${air} ${linked ? 'clickable' : ''}`}>
      <RoomScene room={room} />
      <header className="room-head">
        <h2>
          {linked ? <CardLink to={`/siniflar/${encodeURIComponent(room.id)}`}>{room.name}</CardLink> : room.name}
        </h2>
        <AcLine room={room} />
      </header>
      <p className="visually-hidden">
        {count === null
          ? t('Kişi sayısı bilinmiyor', 'Number of people unknown')
          : t(`${count} / ${capacity} kişi`, `${count} of ${capacity} people`)}
      </p>

      <div className="room-foot">
        {room.has_iot ? (
          light ? (
            <dl>
              <LightSwitch room={room} on={light.on} />
            </dl>
          ) : (
            <p className="muted-text">{t('Işık henüz bağlanmadı', 'Light not connected yet')}</p>
          )
        ) : (
          <p className="muted-text">{t('Işığı ve klimayı görevli kapatır.', 'Staff turn off the light and the AC.')}</p>
        )}
        {/* Sayı güncelken saat yer kaplamasın; bayatladıysa ve detay sayfasında ne zaman geldiği yazar. */}
        {(count === null || !linked) && (
          <p className="muted-text">
            {room.count_ts
              ? t(`Son sayım ${formatMoment(room.count_ts)}`, `Last count ${formatMoment(room.count_ts)}`)
              : t('Henüz sayım gelmedi', 'No count yet')}
          </p>
        )}
      </div>
    </article>
  )
}
