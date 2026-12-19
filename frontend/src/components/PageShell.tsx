import type { ReactNode } from 'react'

type Props = {
  title: string
  description: string
  children?: ReactNode
}

/** Sayfa başlığı ve içeriği. İçerik yoksa "hazırlanıyor" kutusu gösterir. */
export default function PageShell({ title, description, children }: Props) {
  return (
    <section>
      <h1>{title}</h1>
      <p className="muted">{description}</p>
      {children ?? <div className="placeholder">Bu sayfa hazırlanıyor.</div>}
    </section>
  )
}
