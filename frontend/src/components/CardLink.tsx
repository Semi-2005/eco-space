import { Link } from 'react-router'
import Icon from './Icon'

/**
 * Kartın başlığındaki bağlantı; tıklama alanı kartın tamamını kaplar, sağındaki ok kartın açıldığını
 * belli eder. Kart `clickable` sınıfını taşımalı; karttaki düğmeler bağlantının üstünde kalır.
 */
export default function CardLink({ to, children }: { to: string; children: string }) {
  return (
    <Link to={to} className="card-link">
      {children}
      <Icon size={16}>
        <path d="m9 5 7 7-7 7" />
      </Icon>
    </Link>
  )
}
