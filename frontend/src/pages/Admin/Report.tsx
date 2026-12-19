import { useEffect, useState } from 'react'
import { errorText, getWeeklyReport, type WeeklyReport } from '../../api/admin'
import PageShell from '../../components/PageShell'
import SettingsForm from '../../components/SettingsForm'

const DAYS = ['Kapalı', 'Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi', 'Pazar']

const GROUPS = [
  {
    legend: 'Gönderim zamanı',
    note: 'Seçilen gün ve saatte, önceki yedi günün raporu yöneticinin Telegram sohbetine gider.',
    fields: [
      { key: 'report_weekday', label: 'Gün', options: DAYS.map((label, value) => ({ value, label })) },
      {
        key: 'report_hour',
        label: 'Saat',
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
      title="Haftalık rapor"
      description="Tasarruf ve en çok boş kalan sınıflar, haftada bir yöneticiye Telegram mesajı olarak gider."
    >
      <section className="panel">
        <h2>Son 7 günün raporu</h2>
        {!report && !error && <p className="muted-text">Yükleniyor…</p>}
        {error && (
          <p className="error-text" role="alert">
            {error}
          </p>
        )}
        {report && <p className="message-preview">{report.text}</p>}
      </section>
      <SettingsForm groups={GROUPS} />
    </PageShell>
  )
}
