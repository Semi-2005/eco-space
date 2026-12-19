import type { Room } from '../api/client'
import PageShell from '../components/PageShell'
import RoomCard from '../components/RoomCard'
import SavingsBanner from '../components/SavingsBanner'
import { useRooms } from '../hooks/useRooms'

/** "1 sınıf dolu, 2 sınıf boş. 3 ışık ve 2 klima açık." gibi tek bakışta özet. */
function summary(rooms: Room[]) {
  const count = (test: (room: Room) => boolean | undefined) => rooms.filter(test).length
  const unknown = count((room) => room.count === null)
  const parts = [
    `${count((room) => (room.count ?? 0) > 0)} sınıf dolu`,
    `${count((room) => room.count === 0)} sınıf boş`,
  ]
  if (unknown > 0) parts.push(`${unknown} sınıfın kişi sayısı bilinmiyor`)
  return `${parts.join(', ')}. ${count((room) => room.light?.on)} ışık ve ${count((room) => room.ac?.on)} klima açık.`
}

export default function Dashboard() {
  const { rooms, failed } = useRooms()

  return (
    <>
      <SavingsBanner />
      <PageShell title="Sınıflar" description={rooms?.length ? summary(rooms) : 'Kişi sayısı, ışık ve klima durumu.'}>
        {failed && (
          <p className="alert" role="alert">
            Sunucuya ulaşılamıyor, yeniden deneniyor.{rooms && ' Aşağıdaki bilgiler güncel olmayabilir.'}
          </p>
        )}
        {!rooms && !failed && <div className="placeholder">Yükleniyor…</div>}
        {rooms?.length === 0 && (
          <div className="placeholder">Henüz sınıf yok. Yönetim bölümündeki "Sınıflar ve cihazlar" sayfasından ekleyin.</div>
        )}
        {rooms && rooms.length > 0 && (
          <div className="rooms">
            {rooms.map((room) => (
              <RoomCard key={room.id} room={room} />
            ))}
          </div>
        )}
      </PageShell>
    </>
  )
}
