import { getRooms } from '../api/client'
import { usePolling } from './usePolling'

const POLL_MS = 2000

/** Sınıfların anlık durumu. */
export function useRooms() {
  const { data, failed, loadedAt } = usePolling(getRooms, POLL_MS)
  return { rooms: data, failed, loadedAt }
}
