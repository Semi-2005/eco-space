import { useState } from 'react'
import type { Room } from '../api/client'
import PageShell from '../components/PageShell'
import RoomCard from '../components/RoomCard'
import SavingsBanner from '../components/SavingsBanner'
import SlidingHighlight from '../components/SlidingHighlight'
import { useRooms } from '../hooks/useRooms'
import { t } from '../i18n'

const FILTERS: { key: string; label: string; test: (room: Room) => boolean }[] = [
  { key: 'all', label: t('Tümü', 'All'), test: () => true },
  { key: 'busy', label: t('Dolu', 'Occupied'), test: (room) => (room.count ?? 0) > 0 },
  { key: 'empty', label: t('Boş', 'Empty'), test: (room) => room.count === 0 },
  { key: 'light', label: t('Işığı açık', 'Light on'), test: (room) => room.light?.on === true },
  { key: 'ac', label: t('Kliması açık', 'AC on'), test: (room) => room.ac?.on === true },
]

function Rooms({ rooms }: { rooms: Room[] }) {
  const [filter, setFilter] = useState(FILTERS[0])
  const shown = rooms.filter(filter.test)

  return (
    <>
      <div className="filters" role="group" aria-label={t('Sınıfları filtrele', 'Filter rooms', 'Odaları filtrele')}>
        <SlidingHighlight />
        {FILTERS.map((item) => (
          <button key={item.key} type="button" aria-pressed={item === filter} onClick={() => setFilter(item)}>
            {item.label} <span>{rooms.filter(item.test).length}</span>
          </button>
        ))}
      </div>
      {shown.length === 0 ? (
        <div className="placeholder">{t('Şu an bu filtreye uyan sınıf yok.', 'No room matches this filter right now.', 'Şu an bu filtreye uyan oda yok.')}</div>
      ) : (
        <div className="rooms">
          {shown.map((room) => (
            <RoomCard key={room.id} room={room} />
          ))}
        </div>
      )}
    </>
  )
}

export default function Dashboard() {
  const { rooms, failed } = useRooms()
  const unknown = rooms?.filter((room) => room.count === null).length ?? 0

  return (
    <>
      <SavingsBanner />
      <PageShell
        title={t('Sınıflar', 'Rooms', 'Odalar')}
        description={unknown > 0 ? t(`${unknown} sınıfın kişi sayısı bilinmiyor.`, `Number of people unknown in ${unknown} of the rooms.`, `${unknown} odanın kişi sayısı bilinmiyor.`) : t('Kişi sayısı, ışık ve klima durumu.', 'Number of people, light and AC status.')}
      >
        {failed && (
          <p className="alert" role="alert">
            {t('Sunucuya ulaşılamıyor, yeniden deneniyor.', 'The server cannot be reached, retrying.')}{rooms && t(' Aşağıdaki bilgiler güncel olmayabilir.', ' The information below may be out of date.')}
          </p>
        )}
        {!rooms && !failed && <div className="placeholder">{t('Yükleniyor…', 'Loading…')}</div>}
        {rooms?.length === 0 && (
          <div className="placeholder">{t('Henüz sınıf yok. Yönetim bölümündeki "Sınıflar ve cihazlar" sayfasından ekleyin.', 'No rooms yet. Add them on the "Rooms and devices" page in Admin.', 'Henüz oda yok. Yönetim bölümündeki "Odalar ve cihazlar" sayfasından ekleyin.')}</div>
        )}
        {rooms && rooms.length > 0 && <Rooms rooms={rooms} />}
      </PageShell>
    </>
  )
}
