import type { ReactNode } from 'react'

type Props = { children: ReactNode; size?: number; className?: string }

/** 24×24 çizgi simge; rengi metinden alır. Süs sayılır, anlamı yanındaki yazı ya da aria-label taşır. */
export default function Icon({ children, size = 20, className }: Props) {
  return (
    <svg
      className={className}
      viewBox="0 0 24 24"
      width={size}
      height={size}
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {children}
    </svg>
  )
}
