import { Link } from 'react-router'
import PageShell from '../components/PageShell'
import { t } from '../i18n'

export default function NotFound() {
  return (
    <PageShell title={t('Sayfa bulunamadı', 'Page not found')} description={t('Bu adreste bir sayfa yok.', 'There is no page at this address.')}>
      <Link to="/">{t('Sınıflara dön', 'Back to rooms', 'Odalara dön')}</Link>
    </PageShell>
  )
}
