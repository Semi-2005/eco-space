import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { RouterProvider } from 'react-router/dom'
import '@fontsource-variable/lexend'
import './index.css'
import { loadVenue } from './venue'

// Metinler modüller yüklenirken seçilir; bu yüzden önce kullanım yeri öğrenilir, sonra sayfalar yüklenir.
await loadVenue()
const { router } = await import('./router')

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <RouterProvider router={router} />
  </StrictMode>,
)
