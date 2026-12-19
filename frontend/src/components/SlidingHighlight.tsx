import { useLayoutEffect, useRef } from 'react'
import { useLocation } from 'react-router'

/**
 * Menüdeki seçili öğenin arkasındaki vurgu; seçim değişince yeni öğeye kayar. Menünün içine ilk
 * çocuk olarak konur (menü `position: relative` olmalı), seçili öğeyi aria bilgisinden bulur.
 */
export default function SlidingHighlight() {
  const ref = useRef<HTMLSpanElement>(null)
  useLocation() // adres değişince yeniden çizilsin, yeri güncellensin

  useLayoutEffect(() => {
    const highlight = ref.current
    const menu = highlight?.parentElement
    if (!highlight || !menu) return

    function place() {
      const active = menu!.querySelector<HTMLElement>('[aria-current="page"], [aria-pressed="true"]')
      highlight!.hidden = !active
      if (!active) return
      Object.assign(highlight!.style, {
        transform: `translate(${active.offsetLeft}px, ${active.offsetTop}px)`,
        width: `${active.offsetWidth}px`,
        height: `${active.offsetHeight}px`,
      })
      // Yana kayan menüde seçili öğe görünür kalsın; sayfanın kendisi kaymasın.
      const { offsetLeft: left, offsetWidth: width } = active
      if (left < menu!.scrollLeft || left + width > menu!.scrollLeft + menu!.clientWidth) {
        menu!.scrollTo({ left: left - (menu!.clientWidth - width) / 2, behavior: 'smooth' })
      }
    }

    place()
    // Yazı tipi sonradan yüklenince ya da pencere daralınca öğelerin yeri değişir.
    const resize = new ResizeObserver(place)
    for (const item of menu.children) if (item !== highlight) resize.observe(item)
    return () => resize.disconnect()
  })

  return <span ref={ref} className="highlight" aria-hidden="true" />
}
