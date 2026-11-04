"""Generates the auth context, shared components, navigation shell and App router."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent / "frontend"

FILES = {}

# -------------------------------------------------------------------- toasts

FILES["src/components/ToastProvider.tsx"] = '''import { Alert, Snackbar } from '@mui/material'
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
'''

# ---------------------------------------------------------------------- auth

FILES["src/auth/AuthContext.tsx"] = '''import {
  createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode,
} from 'react'
import { api, errorMessage, setUnauthorizedHandler } from '../api/client'
import type { Permissions, SessionUser, SettingsSummary } from '../api/types'

interface AuthState {
  loading: boolean
  user: SessionUser | null
  settings: SettingsSummary | null
  setupRequired: boolean
  backendDown: boolean
  login: (username: string, password: string) => Promise<void>
  logout: () => Promise<void>
  refreshSession: () => Promise<void>
  refreshSettings: () => Promise<void>
  can: (permission: keyof Permissions) => boolean
}

const AuthContext = createContext<AuthState | null>(null)

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [loading, setLoading] = useState(true)
  const [user, setUser] = useState<SessionUser | null>(null)
  const [settings, setSettings] = useState<SettingsSummary | null>(null)
  const [setupRequired, setSetupRequired] = useState(false)
  const [backendDown, setBackendDown] = useState(false)

  const refreshSettings = useCallback(async () => {
    try {
      const { data } = await api.get<SettingsSummary>('/settings/summary')
      setSettings(data)
    } catch {
      // Settings are a nicety; a failure here must not block the app.
    }
  }, [])

  const refreshSession = useCallback(async () => {
    try {
      const { data } = await api.get<SessionUser>('/auth/session')
      if (data.authenticated) {
        setUser(data)
        await refreshSettings()
      } else {
        setUser(null)
      }
      setBackendDown(false)
    } catch (e) {
      setUser(null)
      if (errorMessage(e).includes('not responding')) setBackendDown(true)
    }
  }, [refreshSettings])

  // One startup probe: is the backend up, does it need setting up, are we signed in?
  useEffect(() => {
    let cancelled = false
    const boot = async () => {
      try {
        const { data } = await api.get<{ setupRequired: boolean }>('/setup/status')
        if (cancelled) return
        setSetupRequired(data.setupRequired)
        if (!data.setupRequired) await refreshSession()
        setBackendDown(false)
      } catch (e) {
        if (!cancelled) setBackendDown(errorMessage(e).includes('not responding'))
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    boot()
    return () => { cancelled = true }
  }, [refreshSession])

  // If the server ever reports the session gone, drop straight to the login screen.
  useEffect(() => {
    setUnauthorizedHandler(() => setUser(null))
    return () => setUnauthorizedHandler(null)
  }, [])

  const login = useCallback(async (username: string, password: string) => {
    const { data } = await api.post<SessionUser>('/auth/login', { username, password })
    setUser(data)
    setSetupRequired(false)
    await refreshSettings()
  }, [refreshSettings])

  const logout = useCallback(async () => {
    try {
      await api.post('/auth/logout')
    } finally {
      setUser(null)
    }
  }, [])

  const can = useCallback(
    (permission: keyof Permissions) => Boolean(user?.permissions?.[permission]),
    [user],
  )

  const value = useMemo<AuthState>(() => ({
    loading, user, settings, setupRequired, backendDown,
    login, logout, refreshSession, refreshSettings, can,
  }), [loading, user, settings, setupRequired, backendDown,
       login, logout, refreshSession, refreshSettings, can])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
'''

# ------------------------------------------------------------------ formatting

FILES["src/util/format.ts"] = '''/** Display formatting. The UI uses the real rupee sign; PDFs use a text symbol. */

export const RUPEE = '\\u20B9'

/** 1234567.5 -> "12,34,567.50" using Indian digit grouping. */
export function formatIndian(value: number | string | null | undefined): string {
  const n = typeof value === 'string' ? Number(value) : value
  if (n === null || n === undefined || Number.isNaN(n)) return '0.00'
  const negative = n < 0
  const fixed = Math.abs(n).toFixed(2)
  const [whole, decimals] = fixed.split('.')
  let grouped: string
  if (whole.length <= 3) {
    grouped = whole
  } else {
    const last3 = whole.slice(-3)
    let rest = whole.slice(0, -3)
    const parts: string[] = []
    while (rest.length > 2) {
      parts.unshift(rest.slice(-2))
      rest = rest.slice(0, -2)
    }
    if (rest) parts.unshift(rest)
    grouped = `${parts.join(',')},${last3}`
  }
  return `${negative ? '-' : ''}${grouped}.${decimals}`
}

export function money(value: number | string | null | undefined): string {
  return `${RUPEE} ${formatIndian(value)}`
}

/** Compact money for dashboard tiles: 1.2L, 48.4K. */
export function moneyShort(value: number | null | undefined): string {
  const n = value ?? 0
  const abs = Math.abs(n)
  const sign = n < 0 ? '-' : ''
  if (abs >= 10000000) return `${sign}${RUPEE} ${(abs / 10000000).toFixed(2)} Cr`
  if (abs >= 100000) return `${sign}${RUPEE} ${(abs / 100000).toFixed(2)} L`
  if (abs >= 1000) return `${sign}${RUPEE} ${(abs / 1000).toFixed(1)}K`
  return `${sign}${RUPEE} ${abs.toFixed(0)}`
}

/** ISO date (or date-time) -> DD-MM-YYYY, the format the business uses. */
export function formatDate(value?: string | null): string {
  if (!value) return '-'
  const datePart = value.slice(0, 10)
  const [y, m, d] = datePart.split('-')
  if (!y || !m || !d) return value
  return `${d}-${m}-${y}`
}

export function formatDateTime(value?: string | null): string {
  if (!value) return '-'
  const date = formatDate(value)
  const time = value.length >= 16 ? value.slice(11, 16) : ''
  return time ? `${date} ${time}` : date
}

/** Today in the yyyy-MM-dd form every date input and query parameter wants. */
export function isoToday(): string {
  const now = new Date()
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

export function isoMonthStart(): string {
  return `${isoToday().slice(0, 7)}-01`
}

export function isoDaysAgo(days: number): string {
  const d = new Date()
  d.setDate(d.getDate() - days)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

/** VEHICLE_RECEIVED -> "Vehicle received" */
export function prettyEnum(value?: string | null): string {
  if (!value) return ''
  const lower = value.toLowerCase().replace(/_/g, ' ')
  return lower.charAt(0).toUpperCase() + lower.slice(1)
}

export function quantity(value: number | string | null | undefined): string {
  const n = typeof value === 'string' ? Number(value) : value
  if (n === null || n === undefined || Number.isNaN(n)) return '0'
  return String(Number(n.toFixed(3)))
}

export function fileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

export function initials(name?: string): string {
  if (!name) return '?'
  return name.trim().split(/\\s+/).slice(0, 2).map((p) => p[0]?.toUpperCase() ?? '').join('')
}
'''

# ----------------------------------------------------------- shared components

FILES["src/components/Logo.tsx"] = '''import { Box, Typography } from '@mui/material'

/** The application mark. Inline SVG so it works with no network at all. */
export function Logo({ size = 36, showText = true, subtitle }:
  { size?: number; showText?: boolean; subtitle?: string }) {
  return (
    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }} className="no-select">
      <Box
        component="svg"
        viewBox="0 0 128 128"
        sx={{ width: size, height: size, flexShrink: 0 }}
        aria-label="TorqueBay"
      >
        <defs>
          <linearGradient id="slgMark" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="#FF8A3D" />
            <stop offset="1" stopColor="#FF5A00" />
          </linearGradient>
        </defs>
        <rect width="128" height="128" rx="28" fill="#1B1F26" />
        <rect x="14" y="58" width="100" height="7" rx="3.5" fill="url(#slgMark)" />
        <rect x="14" y="72" width="64" height="5" rx="2.5" fill="url(#slgMark)" opacity="0.55" />
        <rect x="14" y="83" width="38" height="4" rx="2" fill="url(#slgMark)" opacity="0.3" />
        <path
          d="M22 50 L34 32 Q37 28 42 28 L78 28 Q84 28 88 33 L100 50 Z"
          fill="none" stroke="#F2F4F7" strokeWidth="5" strokeLinejoin="round"
        />
        <circle cx="42" cy="50" r="6" fill="#F2F4F7" />
        <circle cx="86" cy="50" r="6" fill="#F2F4F7" />
      </Box>
      {showText && (
        <Box sx={{ minWidth: 0 }}>
          <Typography variant="subtitle1" sx={{ fontWeight: 800, lineHeight: 1.1 }} noWrap>
            TorqueBay
          </Typography>
          <Typography variant="caption" color="text.secondary" noWrap>
            {subtitle ?? 'TorqueBay'}
          </Typography>
        </Box>
      )}
    </Box>
  )
}
'''

FILES["src/components/PageHeader.tsx"] = '''import { Box, Breadcrumbs, Link, Stack, Typography } from '@mui/material'
import { Link as RouterLink } from 'react-router-dom'
import type { ReactNode } from 'react'

export function PageHeader({ title, subtitle, actions, crumbs }: {
  title: string
  subtitle?: string
  actions?: ReactNode
  crumbs?: { label: string; to?: string }[]
}) {
  return (
    <Box sx={{ mb: 3 }}>
      {crumbs && crumbs.length > 0 && (
        <Breadcrumbs sx={{ mb: 0.75, fontSize: '0.8rem' }}>
          {crumbs.map((c) => c.to ? (
            <Link key={c.label} component={RouterLink} to={c.to}
                  underline="hover" color="text.secondary">
              {c.label}
            </Link>
          ) : (
            <Typography key={c.label} variant="body2" color="text.primary">{c.label}</Typography>
          ))}
        </Breadcrumbs>
      )}
      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}
             justifyContent="space-between" alignItems={{ sm: 'center' }}>
        <Box sx={{ minWidth: 0 }}>
          <Typography variant="h5" noWrap>{title}</Typography>
          {subtitle && (
            <Typography variant="body2" color="text.secondary" sx={{ mt: 0.25 }}>
              {subtitle}
            </Typography>
          )}
        </Box>
        {actions && (
          <Stack direction="row" spacing={1} flexShrink={0} alignItems="center">
            {actions}
          </Stack>
        )}
      </Stack>
    </Box>
  )
}
'''

FILES["src/components/StatCard.tsx"] = '''import { Box, Card, CardContent, Stack, Typography } from '@mui/material'
import type { ReactNode } from 'react'

export function StatCard({ label, value, hint, icon, tone = 'default', onClick }: {
  label: string
  value: ReactNode
  hint?: string
  icon?: ReactNode
  tone?: 'default' | 'accent' | 'success' | 'warning' | 'error'
  onClick?: () => void
}) {
  const toneColor = {
    default: 'text.primary',
    accent: 'primary.main',
    success: 'success.main',
    warning: 'warning.main',
    error: 'error.main',
  }[tone]

  return (
    <Card
      onClick={onClick}
      sx={{
        height: '100%',
        cursor: onClick ? 'pointer' : 'default',
        '&:hover': onClick
          ? { borderColor: 'primary.main', transform: 'translateY(-2px)' }
          : undefined,
      }}
    >
      <CardContent sx={{ py: 2, px: 2.25, '&:last-child': { pb: 2 } }}>
        <Stack direction="row" spacing={1.5} alignItems="flex-start">
          {icon && (
            <Box sx={{
              width: 38, height: 38, borderRadius: 2, display: 'flex',
              alignItems: 'center', justifyContent: 'center', flexShrink: 0,
              bgcolor: 'rgba(255,107,26,0.12)', color: 'primary.main',
            }}>
              {icon}
            </Box>
          )}
          <Box sx={{ minWidth: 0, flex: 1 }}>
            <Typography variant="overline" color="text.secondary" display="block" noWrap>
              {label}
            </Typography>
            <Typography variant="h6" sx={{ color: toneColor, lineHeight: 1.25 }} noWrap>
              {value}
            </Typography>
            {hint && (
              <Typography variant="caption" color="text.secondary" noWrap display="block">
                {hint}
              </Typography>
            )}
          </Box>
        </Stack>
      </CardContent>
    </Card>
  )
}
'''

FILES["src/components/StatusChip.tsx"] = '''import { Chip } from '@mui/material'
import { prettyEnum } from '../util/format'

type ChipColor = 'default' | 'primary' | 'secondary' | 'success' | 'warning' | 'error' | 'info'

const COLORS: Record<string, ChipColor> = {
  // Job cards
  BOOKED: 'default',
  VEHICLE_RECEIVED: 'info',
  IN_PROGRESS: 'primary',
  WAITING_FOR_PARTS: 'warning',
  QUALITY_CHECK: 'secondary',
  READY_FOR_DELIVERY: 'success',
  DELIVERED: 'success',
  CANCELLED: 'error',
  // Quotations
  DRAFT: 'default',
  SENT: 'info',
  APPROVED: 'success',
  REJECTED: 'error',
  CONVERTED: 'primary',
  EXPIRED: 'warning',
  // Invoices
  UNPAID: 'error',
  PARTIALLY_PAID: 'warning',
  PAID: 'success',
  // Bookings
  NEW: 'info',
  CONTACTED: 'secondary',
  SCHEDULED: 'primary',
  NO_SHOW: 'error',
  // Attendance
  PRESENT: 'success',
  ABSENT: 'error',
  HALF_DAY: 'warning',
  LEAVE: 'info',
  HOLIDAY: 'default',
  // Leave
  PENDING: 'warning',
  // Stock
  OPENING: 'default',
  PURCHASE: 'success',
  CONSUMPTION: 'primary',
  RETURN: 'info',
  DAMAGE: 'error',
  ADJUSTMENT: 'warning',
}

export function StatusChip({ status, size = 'small' }:
  { status?: string | null; size?: 'small' | 'medium' }) {
  if (!status) return null
  return (
    <Chip
      label={prettyEnum(status)}
      size={size}
      color={COLORS[status] ?? 'default'}
      variant={COLORS[status] ? 'filled' : 'outlined'}
      sx={{ fontSize: '0.72rem', height: size === 'small' ? 22 : 28 }}
    />
  )
}
'''

FILES["src/components/EmptyState.tsx"] = '''import { Box, Button, Stack, Typography } from '@mui/material'
import InboxOutlinedIcon from '@mui/icons-material/InboxOutlined'
import type { ReactNode } from 'react'

export function EmptyState({ title, description, action, icon }: {
  title: string
  description?: string
  action?: ReactNode
  icon?: ReactNode
}) {
  return (
    <Stack alignItems="center" spacing={1.5} sx={{ py: 7, px: 3, textAlign: 'center' }}>
      <Box sx={{
        width: 58, height: 58, borderRadius: '50%', display: 'flex',
        alignItems: 'center', justifyContent: 'center',
        bgcolor: 'rgba(255,255,255,0.04)', color: 'text.disabled',
      }}>
        {icon ?? <InboxOutlinedIcon fontSize="large" />}
      </Box>
      <Typography variant="subtitle1" fontWeight={700}>{title}</Typography>
      {description && (
        <Typography variant="body2" color="text.secondary" sx={{ maxWidth: 440 }}>
          {description}
        </Typography>
      )}
      {action}
    </Stack>
  )
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <EmptyState
      title="That did not load"
      description={message}
      action={onRetry ? <Button onClick={onRetry} variant="outlined">Try again</Button> : undefined}
    />
  )
}
'''

FILES["src/components/ConfirmDialog.tsx"] = '''import {
  Button, Dialog, DialogActions, DialogContent, DialogContentText, DialogTitle,
  TextField,
} from '@mui/material'
import { useState } from 'react'

export function ConfirmDialog({
  open, title, message, confirmLabel = 'Confirm', destructive, busy,
  requireTyping, reasonLabel, onCancel, onConfirm,
}: {
  open: boolean
  title: string
  message: string
  confirmLabel?: string
  destructive?: boolean
  busy?: boolean
  /** When set, the user must type this word exactly - used for restores. */
  requireTyping?: string
  /** When set, a free-text reason is collected and passed to onConfirm. */
  reasonLabel?: string
  onCancel: () => void
  onConfirm: (reason?: string) => void
}) {
  const [typed, setTyped] = useState('')
  const [reason, setReason] = useState('')

  const canConfirm = !busy && (!requireTyping || typed.trim().toUpperCase() === requireTyping.toUpperCase())

  const close = () => {
    setTyped('')
    setReason('')
    onCancel()
  }

  return (
    <Dialog open={open} onClose={close} maxWidth="xs" fullWidth>
      <DialogTitle>{title}</DialogTitle>
      <DialogContent>
        <DialogContentText sx={{ whiteSpace: 'pre-line' }}>{message}</DialogContentText>
        {reasonLabel && (
          <TextField
            label={reasonLabel} value={reason} onChange={(e) => setReason(e.target.value)}
            fullWidth multiline minRows={2} sx={{ mt: 2 }}
          />
        )}
        {requireTyping && (
          <TextField
            label={`Type ${requireTyping} to continue`}
            value={typed} onChange={(e) => setTyped(e.target.value)}
            fullWidth sx={{ mt: 2 }} autoFocus
          />
        )}
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={close} color="inherit" disabled={busy}>Cancel</Button>
        <Button
          onClick={() => onConfirm(reason.trim() || undefined)}
          variant="contained"
          color={destructive ? 'error' : 'primary'}
          disabled={!canConfirm}
        >
          {busy ? 'Working...' : confirmLabel}
        </Button>
      </DialogActions>
    </Dialog>
  )
}
'''

FILES["src/components/DataTable.tsx"] = '''import {
  Box, CircularProgress, Paper, Stack, Table, TableBody, TableCell, TableContainer,
  TableHead, TablePagination, TableRow, TableSortLabel, Typography,
} from '@mui/material'
import { useMemo, useState, type ReactNode } from 'react'
import { EmptyState } from './EmptyState'

export interface Column<T> {
  key: string
  label: string
  /** Cell renderer. Return a string/number for sortable text columns. */
  render: (row: T) => ReactNode
  /** Value used for sorting and searching; defaults to the rendered string. */
  value?: (row: T) => string | number
  align?: 'left' | 'right' | 'center'
  width?: number | string
  sortable?: boolean
  hideBelow?: 'sm' | 'md' | 'lg'
}

/**
 * The one table used by every list screen: client-side sort, paging and an
 * empty state. All data is local, so sorting in the browser is both instant
 * and simpler than paging the API.
 */
export function DataTable<T>({
  columns, rows, loading, emptyTitle, emptyDescription, emptyAction,
  getRowKey, onRowClick, dense = true, initialSort, rowsPerPageOptions = [25, 50, 100],
  footer,
}: {
  columns: Column<T>[]
  rows: T[]
  loading?: boolean
  emptyTitle?: string
  emptyDescription?: string
  emptyAction?: ReactNode
  getRowKey: (row: T, index: number) => string | number
  onRowClick?: (row: T) => void
  dense?: boolean
  initialSort?: { key: string; direction: 'asc' | 'desc' }
  rowsPerPageOptions?: number[]
  footer?: ReactNode
}) {
  const [sortKey, setSortKey] = useState(initialSort?.key ?? '')
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>(initialSort?.direction ?? 'asc')
  const [page, setPage] = useState(0)
  const [perPage, setPerPage] = useState(rowsPerPageOptions[0])

  const sorted = useMemo(() => {
    if (!sortKey) return rows
    const column = columns.find((c) => c.key === sortKey)
    if (!column) return rows
    const valueOf = (row: T) => {
      if (column.value) return column.value(row)
      const rendered = column.render(row)
      return typeof rendered === 'string' || typeof rendered === 'number' ? rendered : ''
    }
    return [...rows].sort((a, b) => {
      const av = valueOf(a)
      const bv = valueOf(b)
      let cmp: number
      if (typeof av === 'number' && typeof bv === 'number') cmp = av - bv
      else cmp = String(av).localeCompare(String(bv), undefined, { numeric: true })
      return sortDir === 'asc' ? cmp : -cmp
    })
  }, [rows, columns, sortKey, sortDir])

  const paged = useMemo(
    () => sorted.slice(page * perPage, page * perPage + perPage),
    [sorted, page, perPage],
  )

  const toggleSort = (key: string) => {
    if (sortKey === key) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'))
    } else {
      setSortKey(key)
      setSortDir('asc')
    }
  }

  const hideSx = (hideBelow?: 'sm' | 'md' | 'lg') =>
    hideBelow ? { display: { xs: 'none', [hideBelow]: 'table-cell' } } : undefined

  if (loading) {
    return (
      <Paper sx={{ py: 8, display: 'flex', justifyContent: 'center' }}>
        <Stack alignItems="center" spacing={2}>
          <CircularProgress size={28} />
          <Typography variant="body2" color="text.secondary">Loading</Typography>
        </Stack>
      </Paper>
    )
  }

  if (rows.length === 0) {
    return (
      <Paper>
        <EmptyState
          title={emptyTitle ?? 'Nothing here yet'}
          description={emptyDescription}
          action={emptyAction}
        />
      </Paper>
    )
  }

  return (
    <Paper>
      <TableContainer>
        <Table size={dense ? 'small' : 'medium'} stickyHeader>
          <TableHead>
            <TableRow>
              {columns.map((c) => (
                <TableCell
                  key={c.key}
                  align={c.align}
                  sx={{ width: c.width, ...hideSx(c.hideBelow) }}
                >
                  {c.sortable === false ? c.label : (
                    <TableSortLabel
                      active={sortKey === c.key}
                      direction={sortKey === c.key ? sortDir : 'asc'}
                      onClick={() => toggleSort(c.key)}
                    >
                      {c.label}
                    </TableSortLabel>
                  )}
                </TableCell>
              ))}
            </TableRow>
          </TableHead>
          <TableBody>
            {paged.map((row, index) => (
              <TableRow
                key={getRowKey(row, index)}
                hover
                onClick={onRowClick ? () => onRowClick(row) : undefined}
                sx={{ cursor: onRowClick ? 'pointer' : 'default' }}
              >
                {columns.map((c) => (
                  <TableCell key={c.key} align={c.align} sx={hideSx(c.hideBelow)}>
                    {c.render(row)}
                  </TableCell>
                ))}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>
      {footer}
      {sorted.length > rowsPerPageOptions[0] && (
        <TablePagination
          component="div"
          count={sorted.length}
          page={page}
          onPageChange={(_, p) => setPage(p)}
          rowsPerPage={perPage}
          onRowsPerPageChange={(e) => { setPerPage(Number(e.target.value)); setPage(0) }}
          rowsPerPageOptions={rowsPerPageOptions}
        />
      )}
      <Box sx={{ display: 'none' }} aria-hidden />
    </Paper>
  )
}
'''

FILES["src/components/SearchField.tsx"] = '''import { InputAdornment, TextField } from '@mui/material'
import SearchIcon from '@mui/icons-material/Search'
import ClearIcon from '@mui/icons-material/Clear'
import IconButton from '@mui/material/IconButton'
import { forwardRef } from 'react'

export const SearchField = forwardRef<HTMLInputElement, {
  value: string
  onChange: (value: string) => void
  placeholder?: string
  width?: number | string
}>(function SearchField({ value, onChange, placeholder = 'Search', width = 280 }, ref) {
  return (
    <TextField
      inputRef={ref}
      value={value}
      onChange={(e) => onChange(e.target.value)}
      placeholder={placeholder}
      sx={{ width }}
      slotProps={{
        input: {
          startAdornment: (
            <InputAdornment position="start">
              <SearchIcon fontSize="small" sx={{ color: 'text.disabled' }} />
            </InputAdornment>
          ),
          endAdornment: value ? (
            <InputAdornment position="end">
              <IconButton size="small" onClick={() => onChange('')} edge="end">
                <ClearIcon fontSize="small" />
              </IconButton>
            </InputAdornment>
          ) : undefined,
        },
      }}
    />
  )
})
'''

FILES["src/components/FormDialog.tsx"] = '''import {
  Button, Dialog, DialogActions, DialogContent, DialogTitle, Divider, Stack,
} from '@mui/material'
import type { ReactNode } from 'react'

export function FormDialog({
  open, title, children, onClose, onSubmit, submitLabel = 'Save', busy,
  maxWidth = 'sm', extraActions, submitDisabled,
}: {
  open: boolean
  title: string
  children: ReactNode
  onClose: () => void
  onSubmit: () => void
  submitLabel?: string
  busy?: boolean
  maxWidth?: 'xs' | 'sm' | 'md' | 'lg'
  extraActions?: ReactNode
  submitDisabled?: boolean
}) {
  return (
    <Dialog open={open} onClose={busy ? undefined : onClose} maxWidth={maxWidth} fullWidth>
      <DialogTitle sx={{ pb: 1.5 }}>{title}</DialogTitle>
      <Divider />
      <form onSubmit={(e) => { e.preventDefault(); onSubmit() }}>
        <DialogContent>
          <Stack spacing={2} sx={{ pt: 0.5 }}>{children}</Stack>
        </DialogContent>
        <Divider />
        <DialogActions sx={{ px: 3, py: 2 }}>
          {extraActions}
          <Button onClick={onClose} color="inherit" disabled={busy}>Cancel</Button>
          <Button type="submit" variant="contained" disabled={busy || submitDisabled}>
            {busy ? 'Saving...' : submitLabel}
          </Button>
        </DialogActions>
      </form>
    </Dialog>
  )
}
'''

FILES["src/components/SectionCard.tsx"] = '''import { Card, CardContent, Divider, Stack, Typography } from '@mui/material'
import type { ReactNode } from 'react'

export function SectionCard({ title, subtitle, actions, children, dense }: {
  title: string
  subtitle?: string
  actions?: ReactNode
  children: ReactNode
  dense?: boolean
}) {
  return (
    <Card sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <Stack direction="row" alignItems="center" justifyContent="space-between"
             sx={{ px: 2.25, py: 1.75, gap: 1 }}>
        <Stack sx={{ minWidth: 0 }}>
          <Typography variant="subtitle2" noWrap>{title}</Typography>
          {subtitle && (
            <Typography variant="caption" color="text.secondary" noWrap>{subtitle}</Typography>
          )}
        </Stack>
        {actions && <Stack direction="row" spacing={0.5} flexShrink={0}>{actions}</Stack>}
      </Stack>
      <Divider />
      <CardContent sx={{
        flex: 1, p: dense ? 0 : 2.25,
        '&:last-child': { pb: dense ? 0 : 2.25 },
      }}>
        {children}
      </CardContent>
    </Card>
  )
}
'''

FILES["src/components/LabelValue.tsx"] = '''import { Stack, Typography } from '@mui/material'
import type { ReactNode } from 'react'

export function LabelValue({ label, value, mono }:
  { label: string; value: ReactNode; mono?: boolean }) {
  return (
    <Stack spacing={0.25} sx={{ minWidth: 0 }}>
      <Typography variant="overline" color="text.secondary" noWrap>{label}</Typography>
      <Typography
        variant="body2"
        sx={{ fontWeight: 600, fontFamily: mono ? 'Consolas, monospace' : undefined }}
      >
        {value ?? '-'}
      </Typography>
    </Stack>
  )
}
'''


def main():
    for name, body in FILES.items():
        target = ROOT / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
    print("wrote %d files" % len(FILES))


if __name__ == "__main__":
    main()
