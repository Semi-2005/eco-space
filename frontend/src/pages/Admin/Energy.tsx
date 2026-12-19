import { Link } from 'react-router'
import PageShell from '../../components/PageShell'
import SettingsForm from '../../components/SettingsForm'

const GROUPS = [
  {
    legend: 'Hesap varsayımları',
    note: 'Enerji panelinde bu değerler açıkça gösterilir. Değişiklik geçmiş günlerin hesabına da uygulanır.',
    fields: [
      { key: 'energy_price_tl_per_kwh', label: 'Elektrik birim fiyatı', unit: 'TL/kWh' },
      { key: 'energy_co2_kg_per_kwh', label: 'Şebeke emisyon faktörü', unit: 'kg/kWh' },
      { key: 'energy_baseline_off_hour', label: 'Sistem olmasaydı en geç kapanış', unit: 'saat' },
    ],
  },
]

export default function AdminEnergy() {
  return (
    <PageShell title="Enerji varsayımları" description="Tasarruf hesabında kullanılan birim fiyat, emisyon faktörü ve kapanış saati.">
      <SettingsForm groups={GROUPS} />
      <p className="muted-text after-form">
        Işık ve klima güçleri <Link to="/yonetim/siniflar">Sınıflar ve cihazlar</Link> sayfasından değiştirilir.
      </p>
    </PageShell>
  )
}
