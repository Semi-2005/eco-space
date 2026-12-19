import { useEffect } from 'react'
import { useSearchParams } from 'react-router'
import { formatTime } from '../format'
import { useCameraCounter } from '../hooks/useCameraCounter'
import { useRooms } from '../hooks/useRooms'

export default function Camera() {
  const { rooms, failed } = useRooms()
  const [params, setParams] = useSearchParams()
  const { videoRef, status, result, error, start, stop } = useCameraCounter()

  // Adresteki ?sinif=B204 seçimi korur: telefonda sayfa yenilenince yeniden seçmek gerekmez.
  const fromUrl = params.get('sinif')
  const ids = rooms?.map((room) => room.id) ?? (fromUrl ? [fromUrl] : [])
  const roomId = fromUrl && ids.includes(fromUrl) ? fromUrl : (ids[0] ?? '')
  const active = status !== 'idle'

  useEffect(() => {
    document.title = 'Kamera | EcoSpace'
  }, [])

  return (
    <main className="content camera">
      <h1>Kamera</h1>
      <p className="muted">Görüntü kaydedilmez, yalnızca kişi sayısı tutulur.</p>

      <label className="field">
        Sınıf
        <select
          value={roomId}
          disabled={active || !roomId}
          onChange={(event) => setParams({ sinif: event.target.value }, { replace: true })}
        >
          {!roomId && <option value="">{failed ? 'Sınıflar yüklenemedi' : 'Yükleniyor…'}</option>}
          {ids.map((id) => (
            <option key={id}>{id}</option>
          ))}
        </select>
      </label>

      <div className="viewfinder">
        <video ref={videoRef} muted playsInline hidden={status !== 'running'} />
        {status !== 'running' && <p>{status === 'starting' ? 'Kamera açılıyor…' : 'Kamera kapalı'}</p>}
      </div>

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      {status === 'running' && (
        <p className="camera-count">
          <strong>{result ? result.count : '–'}</strong> kişi
          <span className="muted-text">
            {result ? `Son sayım ${formatTime(result.at)}` : error ? 'Yeniden deneniyor…' : 'İlk sayım bekleniyor…'}
          </span>
        </p>
      )}

      {active ? (
        <button type="button" className="button secondary" onClick={stop}>
          Durdur
        </button>
      ) : (
        <button type="button" className="button" disabled={!roomId} onClick={() => void start(roomId)}>
          Sayımı başlat
        </button>
      )}
    </main>
  )
}
