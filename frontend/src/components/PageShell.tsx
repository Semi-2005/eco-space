import { useEffect, type ReactNode } from 'react'

type Props = {
  title: string
  description: string
  children: ReactNode
}

/** Sayfa başlığı (sekme başlığıyla birlikte) ve içeriği. */
export default function PageShell({ title, description, children }: Props) {
  useEffect(() => {
    document.title = `${title} | EcoSpace`
  }, [title])

  return (
    <section>
      <h1>{title}</h1>
      <p className="muted">{description}</p>
      {children}
    </section>
  )
}
