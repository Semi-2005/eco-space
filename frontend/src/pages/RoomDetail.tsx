import { useParams } from 'react-router'
import PageShell from '../components/PageShell'

export default function RoomDetail() {
  const { roomId } = useParams()
  return <PageShell title={`Sınıf ${roomId}`} description="Doluluk, cihazlar ve sıradaki ders." />
}
