import { useState } from 'react'
import type { Room } from '../api/client'
import PageShell from '../components/PageShell'
import RoomCard from '../components/RoomCard'
import SavingsBanner from '../components/SavingsBanner'
import SlidingHighlight from '../components/SlidingHighlight'
import { useRooms } from '../hooks/useRooms'

const FILTERS: { key: string; label: string; test: (room: Room) => boolean }[] = [
  { key: 'all', label: 'Tümü', test: () => true },
  { key: 'busy', label: 'Dolu', test: (room) => (room.count ?? 0) > 0 },
  { key: 'empty', label: 'Boş', test: (room) => room.count === 0 },
  { key: 'light', label: 'Işığı açık', test: (room) => room.light?.on === true },
  { key: 'ac', label: 'Kliması açık', test: (room) => room.ac?.on === true },
]

function Rooms({ rooms }: { rooms: Room[] }) {
  const [filter, setFilter] = useState(FILTERS[0])
  const shown = rooms.filter(filter.test)

  return (
    <>
      <div className="filters" role="group" aria-label="Sınıfları filtrele">
        <SlidingHighlight />
        {FILTERS.map((item) => (
          <button key={item.key} type="button" aria-pressed={item === filter} onClick={() => setFilter(item)}>
            {item.label} <span>{rooms.filter(item.test).length}</span>
          </button>
        ))}
      </div>
      {shown.length === 0 ? (
        <div className="placeholder">Şu an bu filtreye uyan sınıf yok.</div>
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
        title="Sınıflar"
        description={unknown > 0 ? `${unknown} sınıfın kişi sayısı bilinmiyor.` : 'Kişi sayısı, ışık ve klima durumu.'}
      >
        {failed && (
          <p className="alert" role="alert">
            Sunucuya ulaşılamıyor, yeniden deneniyor.{rooms && ' Aşağıdaki bilgiler güncel olmayabilir.'}
          </p>
        )}
        {!rooms && !failed && <div className="placeholder">Yükleniyor…</div>}
        {rooms?.length === 0 && (
          <div className="placeholder">Henüz sınıf yok. Yönetim bölümündeki "Sınıf ve cihaz" sayfasından ekleyin.</div>
        )}
        {rooms && rooms.length > 0 && <Rooms rooms={rooms} />}
      </PageShell>
    </>
  )
}
