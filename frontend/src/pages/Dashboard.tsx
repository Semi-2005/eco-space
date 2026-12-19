import PageShell from '../components/PageShell'
import RoomCard from '../components/RoomCard'
import { useRooms } from '../hooks/useRooms'

export default function Dashboard() {
  const { rooms, failed } = useRooms()

  return (
    <PageShell title="Sınıflar" description="Kişi sayısı, ışık ve klima durumu.">
      {failed && (
        <p className="alert" role="alert">
          Sunucuya ulaşılamıyor, yeniden deneniyor.{rooms && ' Aşağıdaki bilgiler güncel olmayabilir.'}
        </p>
      )}
      {!rooms && !failed && <div className="placeholder">Yükleniyor…</div>}
      {rooms?.length === 0 && <div className="placeholder">Henüz sınıf eklenmemiş.</div>}
      {rooms && rooms.length > 0 && (
        <div className="cards">
          {rooms.map((room) => (
            <RoomCard key={room.id} room={room} />
          ))}
        </div>
      )}
    </PageShell>
  )
}
