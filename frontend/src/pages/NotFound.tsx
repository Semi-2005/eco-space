import { Link } from 'react-router'
import PageShell from '../components/PageShell'

export default function NotFound() {
  return (
    <PageShell title="Sayfa bulunamadı" description="Bu adreste bir sayfa yok.">
      <Link to="/">Sınıflara dön</Link>
    </PageShell>
  )
}
