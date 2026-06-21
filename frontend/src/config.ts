// Single source of truth for backend URLs. Vite inlines import.meta.env.VITE_*
// at build/dev-server start; values must point at browser-reachable host ports.
export const API_URL: string =
  import.meta.env.VITE_API_URL || 'http://localhost:8000'

// Derive the WS URL from the API URL (http->ws / https->wss) unless overridden.
export const WS_URL: string =
  import.meta.env.VITE_WS_URL || API_URL.replace(/^http/i, 'ws')
