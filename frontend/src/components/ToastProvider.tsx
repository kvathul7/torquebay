import { Alert, Snackbar } from '@mui/material'
import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react'

type Severity = 'success' | 'error' | 'warning' | 'info'

interface Toast {
  id: number
  message: string
  severity: Severity
}

interface ToastApi {
  notify: (message: string, severity?: Severity) => void
  success: (message: string) => void
  error: (message: string) => void
  warn: (message: string) => void
}

const ToastContext = createContext<ToastApi>({
  notify: () => {}, success: () => {}, error: () => {}, warn: () => {},
})

export const useToast = () => useContext(ToastContext)

let nextId = 1

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([])

  const notify = useCallback((message: string, severity: Severity = 'info') => {
    const id = nextId++
    setToasts((current) => [...current, { id, message, severity }])
  }, [])

  const dismiss = (id: number) =>
    setToasts((current) => current.filter((t) => t.id !== id))

  const api = useMemo<ToastApi>(() => ({
    notify,
    success: (m: string) => notify(m, 'success'),
    error: (m: string) => notify(m, 'error'),
    warn: (m: string) => notify(m, 'warning'),
  }), [notify])

  return (
    <ToastContext.Provider value={api}>
      {children}
      {toasts.map((toast, index) => (
        <Snackbar
          key={toast.id}
          open
          autoHideDuration={toast.severity === 'error' ? 8000 : 4000}
          onClose={() => dismiss(toast.id)}
          anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
          sx={{ mb: index * 7 }}
        >
          <Alert
            severity={toast.severity}
            variant="filled"
            onClose={() => dismiss(toast.id)}
            sx={{ minWidth: 300, maxWidth: 520, alignItems: 'center' }}
          >
            {toast.message}
          </Alert>
        </Snackbar>
      ))}
    </ToastContext.Provider>
  )
}
