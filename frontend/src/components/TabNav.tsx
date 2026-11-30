import { useLayoutEffect, useRef, useState } from 'react'
import { NavLink, useLocation } from 'react-router-dom'

interface Tab {
  to: string
  label: string
  /** Extra path prefixes that should also mark this tab as active. */
  match?: string[]
}

interface Props {
  tabs: Tab[]
  label: string
}

function isActive(tab: Tab, pathname: string) {
  if (tab.to === '/') {
    return pathname === '/' || (tab.match ?? []).some((prefix) => pathname.startsWith(prefix))
  }
  return pathname.startsWith(tab.to)
}

/** Pill-shaped segmented navigation with a sliding indicator. */
function TabNav({ tabs, label }: Props) {
  const { pathname } = useLocation()
  const listRef = useRef<HTMLElement>(null)
  const [indicator, setIndicator] = useState<{ x: number; w: number } | null>(null)
  const activeIndex = tabs.findIndex((tab) => isActive(tab, pathname))

  useLayoutEffect(() => {
    function measure() {
      const list = listRef.current
      const el = list?.querySelectorAll<HTMLElement>('.tab')[activeIndex]
      setIndicator(el ? { x: el.offsetLeft, w: el.offsetWidth } : null)
    }
    measure()
    window.addEventListener('resize', measure)
    void document.fonts?.ready.then(measure)
    return () => window.removeEventListener('resize', measure)
  }, [activeIndex])

  return (
    <nav className="tabs" aria-label={label} ref={listRef}>
      <span
        className="tab-indicator"
        aria-hidden="true"
        style={
          indicator
            ? { width: indicator.w, transform: `translateX(${indicator.x}px)` }
            : { opacity: 0 }
        }
      />
      {tabs.map((tab, index) => (
        <NavLink
          key={tab.to}
          to={tab.to}
          className={`tab${index === activeIndex ? ' is-active' : ''}`}
          aria-current={index === activeIndex ? 'page' : undefined}
        >
          {tab.label}
        </NavLink>
      ))}
    </nav>
  )
}

export default TabNav
