import { useEffect } from 'react'
import { useSearchParams } from 'react-router'
import { formatTime } from '../format'
import { useCameraCounter } from '../hooks/useCameraCounter'
import { useRooms } from '../hooks/useRooms'
import { t } from '../i18n'

export default function Camera() {
  const { rooms, failed } = useRooms()
  const [params, setParams] = useSearchParams()
  const { videoRef, status, result, error, start, stop } = useCameraCounter()

  // Adresteki ?sinif=B204 seçimi korur: telefonda sayfa yenilenince yeniden seçmek gerekmez.
  const fromUrl = params.get('sinif')
  const options = rooms ?? (fromUrl ? [{ id: fromUrl, name: fromUrl }] : [])
  const roomId = (options.find((room) => room.id === fromUrl) ?? options[0])?.id ?? ''
  const active = status !== 'idle'

  useEffect(() => {
    document.title = t('Kamera | EcoSpace', 'Camera | EcoSpace')
  }, [])

  return (
    <main className="content camera">
      <h1>{t('Kamera', 'Camera')}</h1>
      <p className="muted">{t('Görüntü kaydedilmez, yalnızca kişi sayısı tutulur.', 'No image is saved, only the number of people is kept.')}</p>

      <label className="field">
        {t('Sınıf', 'Room', 'Oda')}
        <select
          value={roomId}
          disabled={active || !roomId}
          onChange={(event) => setParams({ sinif: event.target.value }, { replace: true })}
        >
          {!roomId && <option value="">{failed ? t('Sınıflar yüklenemedi', 'Rooms could not be loaded', 'Odalar yüklenemedi') : t('Yükleniyor…', 'Loading…')}</option>}
          {options.map(({ id, name }) => (
            <option key={id} value={id}>
              {name}
            </option>
          ))}
        </select>
      </label>

      <div className="viewfinder">
        <video ref={videoRef} muted playsInline hidden={status !== 'running'} />
        {status !== 'running' && <p>{status === 'starting' ? t('Kamera açılıyor…', 'Starting the camera…') : t('Kamera kapalı', 'Camera off')}</p>}
      </div>

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      {status === 'running' && (
        <p className="camera-count">
          <strong>{result ? result.count : '–'}</strong> {t('kişi', 'people')}
          <span className="muted-text">
            {result ? t(`Son sayım ${formatTime(result.at)}`, `Last count ${formatTime(result.at)}`) : error ? t('Yeniden deneniyor…', 'Retrying…') : t('İlk sayım bekleniyor…', 'Waiting for the first count…')}
          </span>
        </p>
      )}

      {active ? (
        <button type="button" className="button secondary" onClick={stop}>
          {t('Durdur', 'Stop')}
        </button>
      ) : (
        <button type="button" className="button" disabled={!roomId} onClick={() => void start(roomId)}>
          {t('Sayımı başlat', 'Start counting')}
        </button>
      )}
    </main>
  )
}
