import { useEffect, useState } from 'react'
import { errorText, getWeeklyReport, type WeeklyReport } from '../../api/admin'
import PageShell from '../../components/PageShell'
import SettingsForm from '../../components/SettingsForm'
import { lang, t } from '../../i18n'

const DAYS = [t('Kapalı', 'Off'), t('Pazartesi', 'Monday'), t('Salı', 'Tuesday'), t('Çarşamba', 'Wednesday'), t('Perşembe', 'Thursday'), t('Cuma', 'Friday'), t('Cumartesi', 'Saturday'), t('Pazar', 'Sunday')]

const GROUPS = [
  {
    legend: t('Gönderim zamanı', 'Sending time'),
    note: t('Seçilen gün ve saatte, önceki yedi günün raporu yöneticinin Telegram sohbetine gider.', 'On the chosen day and hour, the report for the previous seven days is sent to the admin on Telegram.'),
    fields: [
      { key: 'report_weekday', label: t('Gün', 'Day'), options: DAYS.map((label, value) => ({ value, label })) },
      {
        key: 'report_hour',
        label: t('Saat', 'Hour'),
        options: Array.from({ length: 24 }, (_, value) => ({ value, label: `${String(value).padStart(2, '0')}:00` })),
      },
    ],
  },
]

export default function AdminReport() {
  const [report, setReport] = useState<WeeklyReport | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    getWeeklyReport()
      .then(setReport)
      .catch((cause) => setError(errorText(cause)))
  }, [])

  return (
    <PageShell
      title={t('Haftalık rapor', 'Weekly report')}
      description={t('Tasarruf ve en çok boş kalan sınıflar, haftada bir yöneticiye Telegram mesajı olarak gider.', 'Savings and the rooms that stayed empty the most, sent to the admin once a week as a Telegram message.', 'Tasarruf ve en çok boş kalan odalar, haftada bir yöneticiye Telegram mesajı olarak gider.')}
    >
      <section className="panel">
        <h2>{t('Son 7 günün raporu', 'Report for the last 7 days')}</h2>
        {!report && !error && <p className="muted-text">{t('Yükleniyor…', 'Loading…')}</p>}
        {error && (
          <p className="error-text" role="alert">
            {error}
          </p>
        )}
        {report && lang === 'en' && <p className="muted-text">The Telegram message is sent in Turkish.</p>}
        {report && (
          <p className="message-preview" lang="tr">
            {report.text}
          </p>
        )}
      </section>
      <SettingsForm groups={GROUPS} />
    </PageShell>
  )
}
