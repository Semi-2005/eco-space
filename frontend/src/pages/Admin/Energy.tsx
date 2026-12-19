import { Link } from 'react-router'
import PageShell from '../../components/PageShell'
import SettingsForm from '../../components/SettingsForm'
import { t } from '../../i18n'

const GROUPS = [
  {
    legend: t('Hesap varsayımları', 'Calculation assumptions'),
    note: t('Enerji panelinde bu değerler açıkça gösterilir. Değişiklik geçmiş günlerin hesabına da uygulanır.', 'The energy page shows these values openly. Changes also apply to past days.'),
    fields: [
      { key: 'energy_price_tl_per_kwh', label: t('Elektrik birim fiyatı', 'Electricity unit price'), unit: 'TL/kWh' },
      { key: 'energy_co2_kg_per_kwh', label: t('Şebeke emisyon faktörü', 'Grid emission factor'), unit: 'kg/kWh' },
      { key: 'energy_baseline_off_hour', label: t('Sistem olmasaydı en geç kapanış', 'Latest switch-off without the system'), unit: t('saat', 'hour') },
    ],
  },
]

export default function AdminEnergy() {
  return (
    <PageShell title={t('Enerji varsayımları', 'Energy assumptions')} description={t('Tasarruf hesabında kullanılan birim fiyat, emisyon faktörü ve kapanış saati.', 'The unit price, emission factor and closing hour used in the savings calculation.')}>
      <SettingsForm groups={GROUPS} />
      <p className="muted-text after-form">
        {t(
          <>
            Işık ve klima güçleri <Link to="/yonetim/siniflar">Sınıflar ve cihazlar</Link> sayfasından değiştirilir.
          </>,
          <>
            Light and AC power is changed on the <Link to="/yonetim/siniflar">Rooms and devices</Link> page.
          </>,
          <>
            Işık ve klima güçleri <Link to="/yonetim/siniflar">Odalar ve cihazlar</Link> sayfasından değiştirilir.
          </>,
        )}
      </p>
    </PageShell>
  )
}
