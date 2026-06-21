// Theme resolution + persistence. The actual switch is a `data-theme` attribute on
// <html>; CSS keys all colors off it. Precedence: explicit stored choice > OS
// preference > light. The anti-FOUC script in index.html sets the initial attribute
// before first paint; this module keeps it in sync afterwards.

export type Theme = 'light' | 'dark'

export const STORAGE_KEY = 'theme'

export function systemPrefersDark(): boolean {
  return (
    typeof window !== 'undefined' &&
    window.matchMedia('(prefers-color-scheme: dark)').matches
  )
}

/** The user's explicitly stored choice, or null to mean "follow the OS". */
export function getStoredTheme(): Theme | null {
  try {
    const v = localStorage.getItem(STORAGE_KEY)
    return v === 'light' || v === 'dark' ? v : null
  } catch {
    return null
  }
}

/** explicit choice > system > light */
export function resolveTheme(): Theme {
  return getStoredTheme() ?? (systemPrefersDark() ? 'dark' : 'light')
}

/** Apply a theme to the document (no persistence). */
export function applyTheme(theme: Theme): void {
  document.documentElement.dataset.theme = theme
}

export function persistTheme(theme: Theme): void {
  try {
    localStorage.setItem(STORAGE_KEY, theme)
  } catch {
    /* storage unavailable — keep the in-memory theme only */
  }
}
