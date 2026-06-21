import { useCallback, useEffect, useState } from 'react'
import {
  applyTheme,
  getStoredTheme,
  persistTheme,
  resolveTheme,
  type Theme,
} from '../theme'

export interface UseThemeResult {
  theme: Theme
  toggle: () => void
}

// Reads the theme the anti-FOUC script already applied (so React starts in sync,
// no flash), exposes a toggle that persists the choice, and follows OS changes
// only while the user hasn't made an explicit choice.
export function useTheme(): UseThemeResult {
  const [theme, setTheme] = useState<Theme>(
    () => (document.documentElement.dataset.theme as Theme) || resolveTheme(),
  )

  const toggle = useCallback(() => {
    setTheme((prev) => {
      const next: Theme = prev === 'dark' ? 'light' : 'dark'
      persistTheme(next)
      applyTheme(next)
      return next
    })
  }, [])

  // Follow the OS preference only until the user makes an explicit choice.
  useEffect(() => {
    if (getStoredTheme()) return undefined
    const mql = window.matchMedia('(prefers-color-scheme: dark)')
    const onChange = (e: MediaQueryListEvent) => {
      const next: Theme = e.matches ? 'dark' : 'light'
      applyTheme(next)
      setTheme(next)
    }
    mql.addEventListener('change', onChange)
    return () => mql.removeEventListener('change', onChange)
  }, [theme])

  return { theme, toggle }
}
