interface AppErrorFallbackProps {
  resetErrorBoundary: () => void
}

// App-wide fallback: a render crash shows a recoverable screen instead of a
// blank page. (Async/event-handler errors are surfaced as in-UI error state.)
export default function AppErrorFallback({
  resetErrorBoundary,
}: AppErrorFallbackProps) {
  return (
    <div className="app-error" role="alert">
      <h1>Algo deu errado 😕</h1>
      <p>Ocorreu um erro inesperado na aplicação.</p>
      <button type="button" onClick={resetErrorBoundary}>
        Tentar novamente
      </button>
    </div>
  )
}
