import { useState } from 'react'
import { errorText, updateSettings } from '../../api/admin'
import Icon from '../../components/Icon'
import { BUILDING, SCHOOL } from '../../components/icons'
import { t } from '../../i18n'
import { currentVenue, switchVenue, type Venue } from '../../venue'

const VENUES: { venue: Venue; label: string; words: string; icon: typeof SCHOOL }[] = [
  { venue: 'school', label: t('Okul', 'School'), words: t('sınıf, ders, sınav', 'room, lesson, exam'), icon: SCHOOL },
  { venue: 'office', label: t('Ofis', 'Office'), words: t('oda, toplantı', 'room, meeting'), icon: BUILDING },
]

/** Sistemin kullanıldığı yer. Metinleri, oda ve ders adlarını değiştirir; seçince hemen kaydedilir ve panel yenilenir. */
export default function VenueSwitch() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function choose(venue: Venue) {
    if (venue === currentVenue()) return
    setBusy(true)
    setError(null)
    try {
      await updateSettings({ venue_type: venue })
      switchVenue(venue)
    } catch (cause) {
      setError(errorText(cause))
      setBusy(false)
    }
  }

  return (
    <section className="panel">
      <h2>{t('Kullanım yeri', 'Where it is used')}</h2>
      <p className="muted-text">
        {t(
          'Panelin ve Telegram botunun dili, oda adları ve program buna göre değişir. Kurallar, hesaplar ve ölçümler aynı kalır.',
          'The wording of the panel and the Telegram bot, the room names and the timetable change. Rules, calculations and measurements stay the same.',
        )}
      </p>
      <div className="venues" role="group" aria-label={t('Kullanım yeri', 'Where it is used')}>
        {VENUES.map(({ venue, label, words, icon }) => (
          <button key={venue} type="button" aria-pressed={venue === currentVenue()} disabled={busy} onClick={() => void choose(venue)}>
            <Icon size={26}>{icon}</Icon>
            <strong>{label}</strong>
            <span>{words}</span>
          </button>
        ))}
      </div>
      {error && (
        <p className="error-text" role="alert">
          {error}
        </p>
      )}
    </section>
  )
}
