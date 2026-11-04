"""Generates the application shell: navigation, top bar, shortcuts, router, login/setup."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent / "frontend"

FILES = {}

FILES["src/nav.ts"] = '''import type { Permissions } from './api/types'

export interface NavItem {
  label: string
  path: string
  icon: string
  permission?: keyof Permissions
  group: string
  /** Keyboard shortcut digit, e.g. 1 means Ctrl+1. */
  shortcut?: string
}

/**
 * The single source of truth for navigation. Each entry names the permission
 * that reveals it, so a STAFF login simply never sees the money sections.
 */
export const NAV: NavItem[] = [
  { group: 'Workshop', label: 'Dashboard',   path: '/dashboard',  icon: 'dashboard', shortcut: '1' },
  { group: 'Workshop', label: 'Job Cards',   path: '/job-cards',  icon: 'build',     shortcut: '2' },
  { group: 'Workshop', label: 'Bookings',    path: '/bookings',   icon: 'event',     shortcut: '3',
    permission: 'manageJobCards' },

  { group: 'Customers', label: 'Customers',  path: '/customers',  icon: 'people',    shortcut: '4' },
  { group: 'Customers', label: 'Vehicles',   path: '/vehicles',   icon: 'car' },

  { group: 'Billing', label: 'Quotations',   path: '/quotations', icon: 'request',   shortcut: '5',
    permission: 'manageQuotations' },
  { group: 'Billing', label: 'Invoices',     path: '/invoices',   icon: 'receipt',   shortcut: '6',
    permission: 'manageInvoices' },
  { group: 'Billing', label: 'Payments',     path: '/payments',   icon: 'payments',
    permission: 'recordPayments' },

  { group: 'Stock', label: 'Inventory',      path: '/inventory',  icon: 'inventory', shortcut: '7',
    permission: 'manageInventory' },
  { group: 'Stock', label: 'Suppliers',      path: '/suppliers',  icon: 'local_shipping',
    permission: 'manageSuppliers' },
  { group: 'Stock', label: 'Purchases',      path: '/purchases',  icon: 'shopping',
    permission: 'manageSuppliers' },

  { group: 'Team', label: 'Employees',       path: '/employees',  icon: 'badge',
    permission: 'manageEmployees' },
  { group: 'Team', label: 'Attendance',      path: '/attendance', icon: 'fact_check',
    permission: 'manageJobCards' },

  { group: 'Business', label: 'Expenses',    path: '/expenses',   icon: 'wallet',
    permission: 'manageExpenses' },
  { group: 'Business', label: 'Reports',     path: '/reports',    icon: 'insights',  shortcut: '8',
    permission: 'viewReports' },
  { group: 'Business', label: 'Marketing',   path: '/marketing',  icon: 'campaign',
    permission: 'viewReports' },

  { group: 'Setup', label: 'Services',       path: '/services',   icon: 'list',
    permission: 'manageSettings' },
  { group: 'Setup', label: 'Users',          path: '/users',      icon: 'admin',
    permission: 'manageUsers' },
  { group: 'Setup', label: 'Backup',         path: '/backup',     icon: 'backup',
    permission: 'manageBackups' },
  { group: 'Setup', label: 'Audit Log',      path: '/audit',      icon: 'history',
    permission: 'viewAudit' },
  { group: 'Setup', label: 'Settings',       path: '/settings',   icon: 'settings', shortcut: '9',
    permission: 'manageSettings' },
]

export const NAV_GROUPS = ['Workshop', 'Customers', 'Billing', 'Stock', 'Team', 'Business', 'Setup']
'''

FILES["src/components/NavIcon.tsx"] = '''import DashboardIcon from '@mui/icons-material/SpaceDashboardOutlined'
import BuildIcon from '@mui/icons-material/HandymanOutlined'
import EventIcon from '@mui/icons-material/EventAvailableOutlined'
import PeopleIcon from '@mui/icons-material/PeopleAltOutlined'
import CarIcon from '@mui/icons-material/DirectionsCarFilledOutlined'
import RequestIcon from '@mui/icons-material/RequestQuoteOutlined'
import ReceiptIcon from '@mui/icons-material/ReceiptLongOutlined'
import PaymentsIcon from '@mui/icons-material/PaymentsOutlined'
import InventoryIcon from '@mui/icons-material/Inventory2Outlined'
import ShippingIcon from '@mui/icons-material/LocalShippingOutlined'
import ShoppingIcon from '@mui/icons-material/ShoppingCartOutlined'
import BadgeIcon from '@mui/icons-material/BadgeOutlined'
import FactCheckIcon from '@mui/icons-material/FactCheckOutlined'
import WalletIcon from '@mui/icons-material/AccountBalanceWalletOutlined'
import InsightsIcon from '@mui/icons-material/InsightsOutlined'
import CampaignIcon from '@mui/icons-material/CampaignOutlined'
import ListIcon from '@mui/icons-material/FormatListBulletedOutlined'
import AdminIcon from '@mui/icons-material/AdminPanelSettingsOutlined'
import BackupIcon from '@mui/icons-material/CloudSyncOutlined'
import HistoryIcon from '@mui/icons-material/HistoryOutlined'
import SettingsIcon from '@mui/icons-material/SettingsOutlined'
import type { SvgIconProps } from '@mui/material'

const ICONS: Record<string, React.ComponentType<SvgIconProps>> = {
  dashboard: DashboardIcon,
  build: BuildIcon,
  event: EventIcon,
  people: PeopleIcon,
  car: CarIcon,
  request: RequestIcon,
  receipt: ReceiptIcon,
  payments: PaymentsIcon,
  inventory: InventoryIcon,
  local_shipping: ShippingIcon,
  shopping: ShoppingIcon,
  badge: BadgeIcon,
  fact_check: FactCheckIcon,
  wallet: WalletIcon,
  insights: InsightsIcon,
  campaign: CampaignIcon,
  list: ListIcon,
  admin: AdminIcon,
  backup: BackupIcon,
  history: HistoryIcon,
  settings: SettingsIcon,
}

export function NavIcon({ name, ...props }: { name: string } & SvgIconProps) {
  const Component = ICONS[name] ?? DashboardIcon
  return <Component {...props} />
}
'''

FILES["src/components/AppLayout.tsx"] = '''import {
  AppBar, Avatar, Badge, Box, Chip, Divider, Drawer, IconButton, List, ListItemButton,
  ListItemIcon, ListItemText, ListSubheader, Menu, MenuItem, Stack, Toolbar, Tooltip,
  Typography, useMediaQuery, useTheme,
} from '@mui/material'
import MenuIcon from '@mui/icons-material/Menu'
import NotificationsNoneIcon from '@mui/icons-material/NotificationsNone'
import LogoutIcon from '@mui/icons-material/Logout'
import KeyIcon from '@mui/icons-material/VpnKeyOutlined'
import KeyboardIcon from '@mui/icons-material/KeyboardOutlined'
import SearchIcon from '@mui/icons-material/Search'
import { useEffect, useMemo, useState, type ReactNode } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { NAV, NAV_GROUPS } from '../nav'
import { NavIcon } from './NavIcon'
import { Logo } from './Logo'
import { initials } from '../util/format'
import { NotificationPanel } from './NotificationPanel'
import { ShortcutsDialog } from './ShortcutsDialog'
import { ChangePasswordDialog } from './ChangePasswordDialog'
import { GlobalSearch } from './GlobalSearch'

const DRAWER_WIDTH = 248

export function AppLayout({ children }: { children: ReactNode }) {
  const theme = useTheme()
  const wide = useMediaQuery(theme.breakpoints.up('lg'))
  const [mobileOpen, setMobileOpen] = useState(false)
  const [userMenu, setUserMenu] = useState<null | HTMLElement>(null)
  const [notifyOpen, setNotifyOpen] = useState(false)
  const [shortcutsOpen, setShortcutsOpen] = useState(false)
  const [passwordOpen, setPasswordOpen] = useState(false)
  const [searchOpen, setSearchOpen] = useState(false)
  const [alertCount, setAlertCount] = useState(0)

  const { user, settings, logout, can } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  const visible = useMemo(
    () => NAV.filter((item) => !item.permission || can(item.permission)),
    [can],
  )

  const active = useMemo(() => {
    // Longest matching prefix wins, so /job-cards/12 highlights Job Cards.
    const matches = visible
      .filter((i) => location.pathname === i.path || location.pathname.startsWith(i.path + '/'))
      .sort((a, b) => b.path.length - a.path.length)
    return matches[0]?.path ?? ''
  }, [location.pathname, visible])

  // Keyboard shortcuts: Ctrl+<digit> jumps to a section, Ctrl+K searches,
  // Ctrl+/ lists the shortcuts. These are the operations a busy counter uses.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (!(e.ctrlKey || e.metaKey)) return
      if (e.key === 'k' || e.key === 'K') {
        e.preventDefault()
        setSearchOpen(true)
        return
      }
      if (e.key === '/') {
        e.preventDefault()
        setShortcutsOpen(true)
        return
      }
      const match = visible.find((i) => i.shortcut === e.key)
      if (match) {
        e.preventDefault()
        navigate(match.path)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [visible, navigate])

  const go = (path: string) => {
    navigate(path)
    setMobileOpen(false)
  }

  const drawer = (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <Box sx={{ px: 2.25, py: 2 }}>
        <Logo subtitle={settings?.businessName} />
      </Box>
      <Divider />
      <Box sx={{ flex: 1, overflowY: 'auto', py: 1 }}>
        <List dense disablePadding>
          {NAV_GROUPS.map((group) => {
            const items = visible.filter((i) => i.group === group)
            if (items.length === 0) return null
            return (
              <Box key={group} sx={{ mb: 0.5 }}>
                <ListSubheader
                  disableSticky
                  sx={{
                    bgcolor: 'transparent', color: 'text.disabled', lineHeight: '30px',
                    fontSize: '0.66rem', letterSpacing: '1.3px', fontWeight: 800,
                  }}
                >
                  {group.toUpperCase()}
                </ListSubheader>
                {items.map((item) => {
                  const isActive = active === item.path
                  return (
                    <ListItemButton
                      key={item.path}
                      selected={isActive}
                      onClick={() => go(item.path)}
                      sx={{
                        mx: 1, borderRadius: 2, mb: 0.25, py: 0.75,
                        '&.Mui-selected': {
                          bgcolor: 'rgba(255,107,26,0.14)',
                          '&:hover': { bgcolor: 'rgba(255,107,26,0.2)' },
                        },
                        position: 'relative',
                        ...(isActive && {
                          '&::before': {
                            content: '""', position: 'absolute', left: 0, top: 8, bottom: 8,
                            width: 3, borderRadius: 2, bgcolor: 'primary.main',
                          },
                        }),
                      }}
                    >
                      <ListItemIcon sx={{ minWidth: 34 }}>
                        <NavIcon
                          name={item.icon}
                          fontSize="small"
                          sx={{ color: isActive ? 'primary.main' : 'text.secondary' }}
                        />
                      </ListItemIcon>
                      <ListItemText
                        primary={item.label}
                        slotProps={{
                          primary: {
                            fontSize: '0.875rem',
                            fontWeight: isActive ? 700 : 500,
                            color: isActive ? 'text.primary' : 'text.secondary',
                          },
                        }}
                      />
                      {item.shortcut && (
                        <Typography variant="caption" sx={{ color: 'text.disabled', ml: 1 }}>
                          {item.shortcut}
                        </Typography>
                      )}
                    </ListItemButton>
                  )
                })}
              </Box>
            )
          })}
        </List>
      </Box>
      <Divider />
      <Box sx={{ px: 2, py: 1.25 }}>
        <Typography variant="caption" color="text.disabled" display="block">
          TorqueBay 1.0.0
        </Typography>
        <Typography variant="caption" color="text.disabled" display="block">
          Offline - data stored on this PC
        </Typography>
      </Box>
    </Box>
  )

  return (
    <Box sx={{ display: 'flex', minHeight: '100vh' }}>
      <AppBar
        position="fixed"
        elevation={0}
        sx={{
          width: { lg: `calc(100% - ${DRAWER_WIDTH}px)` },
          ml: { lg: `${DRAWER_WIDTH}px` },
          bgcolor: 'rgba(14,16,19,0.86)',
          backdropFilter: 'blur(12px)',
          borderBottom: '1px solid rgba(255,255,255,0.07)',
        }}
      >
        <Toolbar sx={{ gap: 1 }}>
          {!wide && (
            <IconButton edge="start" onClick={() => setMobileOpen(true)} sx={{ mr: 1 }}>
              <MenuIcon />
            </IconButton>
          )}
          <Typography variant="subtitle1" fontWeight={700} sx={{ flexShrink: 0 }}>
            {visible.find((i) => i.path === active)?.label ?? 'TorqueBay'}
          </Typography>

          <Box sx={{ flex: 1 }} />

          <Tooltip title="Search everything  (Ctrl+K)">
            <IconButton onClick={() => setSearchOpen(true)}>
              <SearchIcon />
            </IconButton>
          </Tooltip>

          <Tooltip title="Keyboard shortcuts  (Ctrl+/)">
            <IconButton onClick={() => setShortcutsOpen(true)}>
              <KeyboardIcon />
            </IconButton>
          </Tooltip>

          <Tooltip title="Alerts">
            <IconButton onClick={() => setNotifyOpen(true)}>
              <Badge badgeContent={alertCount} color="primary" max={99}>
                <NotificationsNoneIcon />
              </Badge>
            </IconButton>
          </Tooltip>

          <Stack
            direction="row" spacing={1.25} alignItems="center"
            onClick={(e) => setUserMenu(e.currentTarget)}
            sx={{ cursor: 'pointer', ml: 0.5, pl: 1, borderRadius: 2, py: 0.5 }}
          >
            <Avatar sx={{
              width: 32, height: 32, bgcolor: 'primary.main',
              color: 'primary.contrastText', fontSize: '0.8rem', fontWeight: 800,
            }}>
              {initials(user?.fullName)}
            </Avatar>
            <Box sx={{ display: { xs: 'none', md: 'block' }, lineHeight: 1 }}>
              <Typography variant="body2" fontWeight={600} noWrap>{user?.fullName}</Typography>
              <Chip
                label={user?.role}
                size="small"
                sx={{ height: 16, fontSize: '0.6rem', mt: 0.25 }}
                color={user?.role === 'ADMIN' ? 'primary' : 'default'}
              />
            </Box>
          </Stack>
        </Toolbar>
      </AppBar>

      <Drawer
        variant={wide ? 'permanent' : 'temporary'}
        open={wide || mobileOpen}
        onClose={() => setMobileOpen(false)}
        sx={{
          width: DRAWER_WIDTH, flexShrink: 0,
          '& .MuiDrawer-paper': {
            width: DRAWER_WIDTH, boxSizing: 'border-box',
            bgcolor: '#12151A', borderRight: '1px solid rgba(255,255,255,0.07)',
          },
        }}
      >
        {drawer}
      </Drawer>

      <Box
        component="main"
        sx={{
          flexGrow: 1, minWidth: 0,
          width: { lg: `calc(100% - ${DRAWER_WIDTH}px)` },
          px: { xs: 2, sm: 3 }, pb: 5, pt: 11,
        }}
      >
        {children}
      </Box>

      <Menu
        anchorEl={userMenu}
        open={Boolean(userMenu)}
        onClose={() => setUserMenu(null)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
        transformOrigin={{ vertical: 'top', horizontal: 'right' }}
        slotProps={{ paper: { sx: { minWidth: 220 } } }}
      >
        <Box sx={{ px: 2, py: 1.25 }}>
          <Typography variant="body2" fontWeight={700}>{user?.fullName}</Typography>
          <Typography variant="caption" color="text.secondary">
            {user?.username} - {user?.role}
          </Typography>
        </Box>
        <Divider />
        <MenuItem onClick={() => { setUserMenu(null); setPasswordOpen(true) }}>
          <ListItemIcon><KeyIcon fontSize="small" /></ListItemIcon>
          Change password
        </MenuItem>
        {can('manageSettings') && (
          <MenuItem onClick={() => { setUserMenu(null); go('/settings') }}>
            <ListItemIcon><NavIcon name="settings" fontSize="small" /></ListItemIcon>
            Settings
          </MenuItem>
        )}
        <Divider />
        <MenuItem onClick={() => { setUserMenu(null); logout() }}>
          <ListItemIcon><LogoutIcon fontSize="small" /></ListItemIcon>
          Sign out
        </MenuItem>
      </Menu>

      <NotificationPanel
        open={notifyOpen}
        onClose={() => setNotifyOpen(false)}
        onCountChange={setAlertCount}
      />
      <ShortcutsDialog
        open={shortcutsOpen}
        onClose={() => setShortcutsOpen(false)}
        items={visible}
      />
      <ChangePasswordDialog open={passwordOpen} onClose={() => setPasswordOpen(false)} />
      <GlobalSearch open={searchOpen} onClose={() => setSearchOpen(false)} />
    </Box>
  )
}
'''

FILES["src/components/ShortcutsDialog.tsx"] = '''import {
  Dialog, DialogContent, DialogTitle, Divider, Stack, Typography, Chip, Box,
} from '@mui/material'
import type { NavItem } from '../nav'

export function ShortcutsDialog({ open, onClose, items }:
  { open: boolean; onClose: () => void; items: NavItem[] }) {
  const navShortcuts = items.filter((i) => i.shortcut)

  const row = (keys: string[], label: string) => (
    <Stack key={label} direction="row" alignItems="center" justifyContent="space-between"
           sx={{ py: 0.65 }}>
      <Typography variant="body2" color="text.secondary">{label}</Typography>
      <Stack direction="row" spacing={0.5}>
        {keys.map((k) => (
          <Chip key={k} label={k} size="small"
                sx={{ fontFamily: 'Consolas, monospace', bgcolor: 'rgba(255,255,255,0.07)' }} />
        ))}
      </Stack>
    </Stack>
  )

  return (
    <Dialog open={open} onClose={onClose} maxWidth="xs" fullWidth>
      <DialogTitle>Keyboard shortcuts</DialogTitle>
      <Divider />
      <DialogContent>
        <Typography variant="overline" color="text.secondary">General</Typography>
        <Box sx={{ mb: 2 }}>
          {row(['Ctrl', 'K'], 'Search customers, vehicles and jobs')}
          {row(['Ctrl', '/'], 'Show this list')}
          {row(['Esc'], 'Close a dialog')}
        </Box>
        <Typography variant="overline" color="text.secondary">Go to</Typography>
        <Box>
          {navShortcuts.map((i) => row(['Ctrl', i.shortcut!], i.label))}
        </Box>
      </DialogContent>
    </Dialog>
  )
}
'''

FILES["src/components/ChangePasswordDialog.tsx"] = '''import { Alert, TextField } from '@mui/material'
import { useState } from 'react'
import { api, errorMessage } from '../api/client'
import { FormDialog } from './FormDialog'
import { useToast } from './ToastProvider'

export function ChangePasswordDialog({ open, onClose, forced }:
  { open: boolean; onClose: () => void; forced?: boolean }) {
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [repeat, setRepeat] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const toast = useToast()

  const reset = () => {
    setCurrent(''); setNext(''); setRepeat(''); setError('')
  }

  const submit = async () => {
    setError('')
    if (next !== repeat) {
      setError('The two new passwords do not match.')
      return
    }
    setBusy(true)
    try {
      await api.post('/auth/change-password', { currentPassword: current, newPassword: next })
      toast.success('Your password has been changed.')
      reset()
      onClose()
    } catch (e) {
      setError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <FormDialog
      open={open}
      title="Change your password"
      onClose={() => { reset(); onClose() }}
      onSubmit={submit}
      submitLabel="Change password"
      busy={busy}
      maxWidth="xs"
    >
      {forced && (
        <Alert severity="warning">
          An administrator has asked you to set a new password before continuing.
        </Alert>
      )}
      {error && <Alert severity="error">{error}</Alert>}
      <TextField
        label="Current password" type="password" value={current} autoFocus
        onChange={(e) => setCurrent(e.target.value)} required fullWidth
      />
      <TextField
        label="New password" type="password" value={next}
        onChange={(e) => setNext(e.target.value)} required fullWidth
        helperText="At least 8 characters, with a letter and a number."
      />
      <TextField
        label="Repeat new password" type="password" value={repeat}
        onChange={(e) => setRepeat(e.target.value)} required fullWidth
      />
    </FormDialog>
  )
}
'''

FILES["src/components/NotificationPanel.tsx"] = '''import {
  Box, Divider, Drawer, IconButton, List, ListItemButton, ListItemText, Stack,
  Typography, Chip,
} from '@mui/material'
import CloseIcon from '@mui/icons-material/Close'
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import type { Booking, JobCardSummary, Product } from '../api/types'
import { formatDate, money } from '../util/format'
import { EmptyState } from './EmptyState'
import { useAuth } from '../auth/AuthContext'

interface Alert {
  id: string
  title: string
  detail: string
  severity: 'warning' | 'error' | 'info'
  path: string
}

/**
 * The things that need someone's attention today: overdue jobs, cars ready for
 * collection, parts that have run low, follow-ups that are due and invoices
 * still unpaid. Derived from live data rather than stored notifications.
 */
export function NotificationPanel({ open, onClose, onCountChange }: {
  open: boolean
  onClose: () => void
  onCountChange: (count: number) => void
}) {
  const [alerts, setAlerts] = useState<Alert[]>([])
  const navigate = useNavigate()
  const { can } = useAuth()

  useEffect(() => {
    let cancelled = false

    const load = async () => {
      const found: Alert[] = []
      try {
        const { data: delayed } = await api.get<JobCardSummary[]>('/job-cards/delayed')
        delayed.forEach((j) => found.push({
          id: `delay-${j.jobCard.id}`,
          title: `${j.jobCard.jobNumber} is past its promised date`,
          detail: `${j.registrationNo} - ${j.customerName} - promised ${formatDate(j.jobCard.promisedDate)}`,
          severity: 'error',
          path: `/job-cards/${j.jobCard.id}`,
        }))

        const { data: board } = await api.get<JobCardSummary[]>('/job-cards/board')
        board.filter((j) => j.jobCard.status === 'READY_FOR_DELIVERY').forEach((j) => found.push({
          id: `ready-${j.jobCard.id}`,
          title: `${j.registrationNo} is ready for delivery`,
          detail: `${j.customerName} - ${j.customerPhone}`,
          severity: 'info',
          path: `/job-cards/${j.jobCard.id}`,
        }))
        board.filter((j) => j.jobCard.status === 'WAITING_FOR_PARTS').forEach((j) => found.push({
          id: `parts-${j.jobCard.id}`,
          title: `${j.jobCard.jobNumber} is waiting for parts`,
          detail: `${j.registrationNo} - ${j.vehicleDescription}`,
          severity: 'warning',
          path: `/job-cards/${j.jobCard.id}`,
        }))

        if (can('manageJobCards')) {
          const { data: followUps } = await api.get<Booking[]>('/bookings/follow-ups')
          followUps.forEach((b) => found.push({
            id: `follow-${b.id}`,
            title: `Follow up with ${b.customerName}`,
            detail: `${b.phone} - due ${formatDate(b.followUpDate)}`,
            severity: 'warning',
            path: '/bookings',
          }))
        }

        if (can('manageInventory')) {
          const { data: low } = await api.get<Product[]>('/inventory/low-stock')
          low.forEach((p) => found.push({
            id: `stock-${p.id}`,
            title: `${p.name} is low on stock`,
            detail: `${p.stockQuantity} ${p.unit} left, reorder at ${p.reorderLevel}`,
            severity: 'warning',
            path: '/inventory',
          }))
        }

        if (can('manageInvoices')) {
          const { data: outstanding } = await api.get<{ invoice: { id: number; invoiceNumber: string; balanceDue: number }; customerName: string }[]>('/invoices/outstanding')
          outstanding.slice(0, 10).forEach((i) => found.push({
            id: `due-${i.invoice.id}`,
            title: `${i.invoice.invoiceNumber} is unpaid`,
            detail: `${i.customerName} owes ${money(i.invoice.balanceDue)}`,
            severity: 'info',
            path: `/invoices/${i.invoice.id}`,
          }))
        }
      } catch {
        // An alert panel must never break the application.
      }
      if (!cancelled) {
        setAlerts(found)
        onCountChange(found.length)
      }
    }

    load()
    const timer = window.setInterval(load, 120000)
    return () => { cancelled = true; window.clearInterval(timer) }
  }, [can, onCountChange])

  return (
    <Drawer anchor="right" open={open} onClose={onClose}
            slotProps={{ paper: { sx: { width: { xs: '100%', sm: 420 } } } }}>
      <Stack direction="row" alignItems="center" justifyContent="space-between"
             sx={{ px: 2.5, py: 2 }}>
        <Stack>
          <Typography variant="subtitle1" fontWeight={700}>Needs attention</Typography>
          <Typography variant="caption" color="text.secondary">
            {alerts.length} item{alerts.length === 1 ? '' : 's'}
          </Typography>
        </Stack>
        <IconButton onClick={onClose}><CloseIcon /></IconButton>
      </Stack>
      <Divider />
      <Box sx={{ overflowY: 'auto', flex: 1 }}>
        {alerts.length === 0 ? (
          <EmptyState
            title="Nothing needs attention"
            description="No overdue jobs, no low stock and no follow-ups due. Good day."
          />
        ) : (
          <List disablePadding>
            {alerts.map((a) => (
              <ListItemButton
                key={a.id}
                onClick={() => { navigate(a.path); onClose() }}
                sx={{ alignItems: 'flex-start', py: 1.5 }}
              >
                <ListItemText
                  primary={
                    <Stack direction="row" spacing={1} alignItems="center">
                      <Typography variant="body2" fontWeight={600}>{a.title}</Typography>
                      <Chip
                        label={a.severity === 'error' ? 'Overdue'
                          : a.severity === 'warning' ? 'Action' : 'Info'}
                        size="small"
                        color={a.severity === 'error' ? 'error'
                          : a.severity === 'warning' ? 'warning' : 'info'}
                        sx={{ height: 18, fontSize: '0.6rem' }}
                      />
                    </Stack>
                  }
                  secondary={a.detail}
                  slotProps={{ secondary: { variant: 'caption' } }}
                />
              </ListItemButton>
            ))}
          </List>
        )}
      </Box>
    </Drawer>
  )
}
'''

FILES["src/components/GlobalSearch.tsx"] = '''import {
  Dialog, DialogContent, InputAdornment, List, ListItemButton, ListItemText,
  Stack, TextField, Typography, Chip, Divider,
} from '@mui/material'
import SearchIcon from '@mui/icons-material/Search'
import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import type { Customer, JobCardSummary, Vehicle } from '../api/types'
import { EmptyState } from './EmptyState'

interface Hit {
  kind: 'Customer' | 'Vehicle' | 'Job card'
  primary: string
  secondary: string
  path: string
}

/** Ctrl+K search across customers, vehicles and job cards. */
export function GlobalSearch({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [query, setQuery] = useState('')
  const [hits, setHits] = useState<Hit[]>([])
  const [searching, setSearching] = useState(false)
  const navigate = useNavigate()
  const inputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    if (open) {
      setQuery('')
      setHits([])
      setTimeout(() => inputRef.current?.focus(), 80)
    }
  }, [open])

  useEffect(() => {
    const term = query.trim()
    if (term.length < 2) {
      setHits([])
      return
    }
    let cancelled = false
    setSearching(true)
    // Debounced so typing does not fire a request per keystroke.
    const timer = window.setTimeout(async () => {
      const found: Hit[] = []
      try {
        const [customers, vehicles, jobs] = await Promise.all([
          api.get<Customer[]>('/customers', { params: { q: term } }).catch(() => ({ data: [] })),
          api.get<Vehicle[]>('/vehicles', { params: { q: term } }).catch(() => ({ data: [] })),
          api.get<JobCardSummary[]>('/job-cards', { params: { q: term } }).catch(() => ({ data: [] })),
        ])
        customers.data.slice(0, 6).forEach((c) => found.push({
          kind: 'Customer', primary: c.name,
          secondary: [c.phone, c.city].filter(Boolean).join(' - '),
          path: `/customers/${c.id}`,
        }))
        vehicles.data.slice(0, 6).forEach((v) => found.push({
          kind: 'Vehicle', primary: v.registrationNo,
          secondary: [v.brand, v.model, v.color].filter(Boolean).join(' '),
          path: `/vehicles/${v.id}`,
        }))
        jobs.data.slice(0, 6).forEach((j) => found.push({
          kind: 'Job card', primary: j.jobCard.jobNumber,
          secondary: `${j.registrationNo} - ${j.customerName}`,
          path: `/job-cards/${j.jobCard.id}`,
        }))
      } catch {
        // Search failing is not worth an error dialog.
      }
      if (!cancelled) {
        setHits(found)
        setSearching(false)
      }
    }, 280)
    return () => { cancelled = true; window.clearTimeout(timer) }
  }, [query])

  const open_ = (path: string) => {
    navigate(path)
    onClose()
  }

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth
            slotProps={{ paper: { sx: { position: 'fixed', top: 80, m: 0 } } }}>
      <DialogContent sx={{ p: 0 }}>
        <TextField
          inputRef={inputRef}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search a customer, registration number or job card"
          fullWidth
          size="medium"
          slotProps={{
            input: {
              disableUnderline: true,
              startAdornment: (
                <InputAdornment position="start">
                  <SearchIcon sx={{ color: 'text.disabled' }} />
                </InputAdornment>
              ),
            },
          }}
          sx={{
            px: 2, py: 1.5,
            '& fieldset': { border: 'none' },
          }}
        />
        <Divider />
        {hits.length === 0 ? (
          <EmptyState
            title={query.trim().length < 2 ? 'Start typing'
              : searching ? 'Searching' : 'No matches'}
            description={query.trim().length < 2
              ? 'Two characters are enough. Try a phone number or a registration.'
              : searching ? undefined : 'Nothing matched that. Check the spelling.'}
          />
        ) : (
          <List disablePadding sx={{ maxHeight: 420, overflowY: 'auto' }}>
            {hits.map((h) => (
              <ListItemButton key={`${h.kind}-${h.path}`} onClick={() => open_(h.path)}>
                <ListItemText
                  primary={
                    <Stack direction="row" spacing={1} alignItems="center">
                      <Typography variant="body2" fontWeight={600}>{h.primary}</Typography>
                      <Chip label={h.kind} size="small"
                            sx={{ height: 18, fontSize: '0.6rem' }} />
                    </Stack>
                  }
                  secondary={h.secondary}
                  slotProps={{ secondary: { variant: 'caption' } }}
                />
              </ListItemButton>
            ))}
          </List>
        )}
      </DialogContent>
    </Dialog>
  )
}
'''

FILES["src/pages/LoginPage.tsx"] = '''import {
  Alert, Box, Button, Card, CardContent, Stack, TextField, Typography, Divider,
} from '@mui/material'
import { useState } from 'react'
import { useAuth } from '../auth/AuthContext'
import { errorMessage } from '../api/client'
import { Logo } from '../components/Logo'

export function LoginPage() {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const { login } = useAuth()

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      await login(username.trim(), password)
    } catch (err) {
      setError(errorMessage(err))
      setPassword('')
    } finally {
      setBusy(false)
    }
  }

  return (
    <Box sx={{
      minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center',
      p: 3,
      background: 'radial-gradient(1100px 520px at 18% -10%, rgba(255,107,26,0.14), transparent 60%), #0E1013',
    }}>
      <Card sx={{ width: '100%', maxWidth: 420 }}>
        <CardContent sx={{ p: 4 }}>
          <Stack spacing={3}>
            <Stack spacing={2} alignItems="center" textAlign="center">
              <Logo size={56} showText={false} />
              <Box>
                <Typography variant="h5">TorqueBay</Typography>
                <Typography variant="body2" color="text.secondary">
                  TorqueBay
                </Typography>
                <Typography variant="caption" color="text.disabled">
                  , Kerala
                </Typography>
              </Box>
            </Stack>

            <Divider />

            {error && <Alert severity="error">{error}</Alert>}

            <form onSubmit={submit}>
              <Stack spacing={2}>
                <TextField
                  label="Username" value={username} autoFocus fullWidth size="medium"
                  onChange={(e) => setUsername(e.target.value)}
                  autoComplete="username" required
                />
                <TextField
                  label="Password" type="password" value={password} fullWidth size="medium"
                  onChange={(e) => setPassword(e.target.value)}
                  autoComplete="current-password" required
                />
                <Button
                  type="submit" variant="contained" size="large" fullWidth
                  disabled={busy || !username.trim() || !password}
                >
                  {busy ? 'Signing in...' : 'Sign in'}
                </Button>
              </Stack>
            </form>

            <Typography variant="caption" color="text.disabled" textAlign="center">
              This workstation holds your business data. Keep your password private.
            </Typography>
          </Stack>
        </CardContent>
      </Card>
    </Box>
  )
}
'''

FILES["src/pages/SetupPage.tsx"] = '''import {
  Alert, Box, Button, Card, CardContent, Divider, FormControlLabel, Step, StepLabel,
  Stepper, Switch, TextField, Typography, Stack,
} from '@mui/material'
import { useState } from 'react'
import { api, errorMessage } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { Logo } from '../components/Logo'

const STEPS = ['Your workshop', 'Administrator account', 'Billing']

/**
 * First-run wizard. The product ships with no accounts at all, so this is the
 * only way an administrator comes into existence.
 */
export function SetupPage() {
  const [step, setStep] = useState(0)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const { login } = useAuth()

  const [form, setForm] = useState({
    businessName: 'TorqueBay',
    businessPhone: '',
    businessEmail: '',
    businessAddress: '',
    fullName: '',
    username: '',
    password: '',
    repeatPassword: '',
    invoicePrefix: 'SLG',
    taxEnabled: false,
    taxPercent: '18',
  })

  const set = (key: keyof typeof form) => (value: string | boolean) =>
    setForm((f) => ({ ...f, [key]: value }))

  const stepValid = () => {
    if (step === 0) return form.businessName.trim().length > 1
    if (step === 1) {
      return form.fullName.trim().length > 1
        && form.username.trim().length >= 3
        && form.password.length >= 8
        && form.password === form.repeatPassword
    }
    return true
  }

  const finish = async () => {
    setError('')
    setBusy(true)
    try {
      await api.post('/setup/admin', {
        username: form.username.trim().toLowerCase(),
        fullName: form.fullName.trim(),
        password: form.password,
        businessName: form.businessName.trim(),
        businessPhone: form.businessPhone.trim(),
        businessEmail: form.businessEmail.trim(),
        businessAddress: form.businessAddress.trim(),
        invoicePrefix: form.invoicePrefix.trim() || 'SLG',
        taxEnabled: form.taxEnabled,
        taxPercent: form.taxPercent,
      })
      // Straight into the application rather than making them type it again.
      await login(form.username.trim().toLowerCase(), form.password)
    } catch (e) {
      setError(errorMessage(e))
      setStep(1)
    } finally {
      setBusy(false)
    }
  }

  return (
    <Box sx={{
      minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', p: 3,
      background: 'radial-gradient(1100px 520px at 80% -10%, rgba(255,107,26,0.14), transparent 60%), #0E1013',
    }}>
      <Card sx={{ width: '100%', maxWidth: 580 }}>
        <CardContent sx={{ p: 4 }}>
          <Stack spacing={3}>
            <Stack direction="row" spacing={2} alignItems="center">
              <Logo size={46} showText={false} />
              <Box>
                <Typography variant="h6">Welcome to TorqueBay</Typography>
                <Typography variant="body2" color="text.secondary">
                  A few details and your workshop is ready.
                </Typography>
              </Box>
            </Stack>

            <Stepper activeStep={step} alternativeLabel>
              {STEPS.map((label) => (
                <Step key={label}><StepLabel>{label}</StepLabel></Step>
              ))}
            </Stepper>

            <Divider />

            {error && <Alert severity="error">{error}</Alert>}

            {step === 0 && (
              <Stack spacing={2}>
                <TextField
                  label="Business name" value={form.businessName} required fullWidth autoFocus
                  onChange={(e) => set('businessName')(e.target.value)}
                />
                <TextField
                  label="Address" value={form.businessAddress} fullWidth multiline minRows={2}
                  onChange={(e) => set('businessAddress')(e.target.value)}
                />
                <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
                  <TextField
                    label="Phone" value={form.businessPhone} fullWidth
                    onChange={(e) => set('businessPhone')(e.target.value)}
                  />
                  <TextField
                    label="Email" value={form.businessEmail} fullWidth
                    onChange={(e) => set('businessEmail')(e.target.value)}
                  />
                </Stack>
                <Alert severity="info">
                  These appear on every invoice, quotation and receipt you print.
                  You can change them later in Settings.
                </Alert>
              </Stack>
            )}

            {step === 1 && (
              <Stack spacing={2}>
                <TextField
                  label="Your full name" value={form.fullName} required fullWidth autoFocus
                  onChange={(e) => set('fullName')(e.target.value)}
                />
                <TextField
                  label="Username" value={form.username} required fullWidth
                  onChange={(e) => set('username')(e.target.value.toLowerCase())}
                  helperText="Lowercase letters, digits, dot, underscore or hyphen."
                />
                <TextField
                  label="Password" type="password" value={form.password} required fullWidth
                  onChange={(e) => set('password')(e.target.value)}
                  helperText="At least 8 characters, with a letter and a number."
                />
                <TextField
                  label="Repeat password" type="password" value={form.repeatPassword} required
                  fullWidth onChange={(e) => set('repeatPassword')(e.target.value)}
                  error={Boolean(form.repeatPassword) && form.password !== form.repeatPassword}
                  helperText={
                    form.repeatPassword && form.password !== form.repeatPassword
                      ? 'The passwords do not match.' : ' '
                  }
                />
                <Alert severity="warning">
                  This is the owner account. There is no way to recover it if the
                  password is lost, so write it down somewhere safe.
                </Alert>
              </Stack>
            )}

            {step === 2 && (
              <Stack spacing={2}>
                <TextField
                  label="Invoice number prefix" value={form.invoicePrefix} fullWidth
                  onChange={(e) => set('invoicePrefix')(e.target.value.toUpperCase())}
                  helperText="Invoices will be numbered like SLG0001."
                />
                <FormControlLabel
                  control={
                    <Switch
                      checked={form.taxEnabled}
                      onChange={(e) => set('taxEnabled')(e.target.checked)}
                    />
                  }
                  label="Charge GST on invoices"
                />
                {form.taxEnabled && (
                  <TextField
                    label="Default GST percentage" value={form.taxPercent} fullWidth
                    onChange={(e) => set('taxPercent')(e.target.value)}
                  />
                )}
                <Alert severity="info">
                  Currency is the Indian Rupee, dates read DD-MM-YYYY and the
                  financial year starts in April. All of it is adjustable in Settings.
                </Alert>
              </Stack>
            )}

            <Divider />

            <Stack direction="row" spacing={1} justifyContent="space-between">
              <Button
                onClick={() => setStep((s) => s - 1)}
                disabled={step === 0 || busy}
                color="inherit"
              >
                Back
              </Button>
              {step < STEPS.length - 1 ? (
                <Button
                  variant="contained" onClick={() => setStep((s) => s + 1)}
                  disabled={!stepValid()}
                >
                  Continue
                </Button>
              ) : (
                <Button variant="contained" onClick={finish} disabled={busy}>
                  {busy ? 'Setting up...' : 'Finish and sign in'}
                </Button>
              )}
            </Stack>
          </Stack>
        </CardContent>
      </Card>
    </Box>
  )
}
'''

FILES["src/pages/BackendDownPage.tsx"] = '''import { Box, Button, Card, CardContent, Stack, Typography } from '@mui/material'
import ReportProblemOutlinedIcon from '@mui/icons-material/ReportProblemOutlined'

/**
 * Shown when the API cannot be reached at all, which for a desktop build means
 * the bundled service has stopped. Tells the owner what to do rather than
 * showing a blank screen.
 */
export function BackendDownPage({ onRetry }: { onRetry: () => void }) {
  return (
    <Box sx={{
      minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', p: 3,
    }}>
      <Card sx={{ maxWidth: 520 }}>
        <CardContent sx={{ p: 4 }}>
          <Stack spacing={2.5} alignItems="center" textAlign="center">
            <ReportProblemOutlinedIcon sx={{ fontSize: 48, color: 'warning.main' }} />
            <Typography variant="h6">The TorqueBay service is not running</Typography>
            <Typography variant="body2" color="text.secondary">
              The application could not reach its own service on this PC. Your
              business data is untouched and still on this machine.
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Close TorqueBay completely and open it again from the desktop
              icon. If it keeps happening, restart Windows and try once more.
            </Typography>
            <Button variant="contained" onClick={onRetry}>Try connecting again</Button>
          </Stack>
        </CardContent>
      </Card>
    </Box>
  )
}
'''

FILES["src/App.tsx"] = '''import { Box, CircularProgress, Stack, Typography } from '@mui/material'
import { Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './auth/AuthContext'
import { AppLayout } from './components/AppLayout'
import { Logo } from './components/Logo'
import { LoginPage } from './pages/LoginPage'
import { SetupPage } from './pages/SetupPage'
import { BackendDownPage } from './pages/BackendDownPage'
import { DashboardPage } from './pages/DashboardPage'
import { CustomersPage } from './pages/CustomersPage'
import { CustomerDetailPage } from './pages/CustomerDetailPage'
import { VehiclesPage } from './pages/VehiclesPage'
import { VehicleDetailPage } from './pages/VehicleDetailPage'
import { JobCardsPage } from './pages/JobCardsPage'
import { JobCardDetailPage } from './pages/JobCardDetailPage'
import { BookingsPage } from './pages/BookingsPage'
import { QuotationsPage } from './pages/QuotationsPage'
import { QuotationDetailPage } from './pages/QuotationDetailPage'
import { InvoicesPage } from './pages/InvoicesPage'
import { InvoiceDetailPage } from './pages/InvoiceDetailPage'
import { PaymentsPage } from './pages/PaymentsPage'
import { InventoryPage } from './pages/InventoryPage'
import { SuppliersPage } from './pages/SuppliersPage'
import { PurchasesPage } from './pages/PurchasesPage'
import { EmployeesPage } from './pages/EmployeesPage'
import { AttendancePage } from './pages/AttendancePage'
import { ExpensesPage } from './pages/ExpensesPage'
import { ServicesPage } from './pages/ServicesPage'
import { ReportsPage } from './pages/ReportsPage'
import { MarketingPage } from './pages/MarketingPage'
import { SettingsPage } from './pages/SettingsPage'
import { UsersPage } from './pages/UsersPage'
import { AuditPage } from './pages/AuditPage'
import { BackupPage } from './pages/BackupPage'
import { ChangePasswordDialog } from './components/ChangePasswordDialog'

function Splash() {
  return (
    <Box sx={{
      minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center',
    }}>
      <Stack spacing={3} alignItems="center">
        <Logo size={58} showText={false} />
        <CircularProgress size={26} />
        <Typography variant="body2" color="text.secondary">Starting TorqueBay</Typography>
      </Stack>
    </Box>
  )
}

export default function App() {
  const { loading, user, setupRequired, backendDown, refreshSession } = useAuth()

  if (loading) return <Splash />
  if (backendDown) return <BackendDownPage onRetry={() => window.location.reload()} />
  if (setupRequired) return <SetupPage />
  if (!user) {
    return (
      <Routes>
        <Route path="*" element={<LoginPage />} />
      </Routes>
    )
  }

  return (
    <>
      <AppLayout>
        <Routes>
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/login" element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<DashboardPage />} />

          <Route path="/customers" element={<CustomersPage />} />
          <Route path="/customers/:id" element={<CustomerDetailPage />} />
          <Route path="/vehicles" element={<VehiclesPage />} />
          <Route path="/vehicles/:id" element={<VehicleDetailPage />} />

          <Route path="/job-cards" element={<JobCardsPage />} />
          <Route path="/job-cards/:id" element={<JobCardDetailPage />} />
          <Route path="/bookings" element={<BookingsPage />} />

          <Route path="/quotations" element={<QuotationsPage />} />
          <Route path="/quotations/:id" element={<QuotationDetailPage />} />
          <Route path="/invoices" element={<InvoicesPage />} />
          <Route path="/invoices/:id" element={<InvoiceDetailPage />} />
          <Route path="/payments" element={<PaymentsPage />} />

          <Route path="/inventory" element={<InventoryPage />} />
          <Route path="/suppliers" element={<SuppliersPage />} />
          <Route path="/purchases" element={<PurchasesPage />} />

          <Route path="/employees" element={<EmployeesPage />} />
          <Route path="/attendance" element={<AttendancePage />} />

          <Route path="/expenses" element={<ExpensesPage />} />
          <Route path="/reports" element={<ReportsPage />} />
          <Route path="/marketing" element={<MarketingPage />} />

          <Route path="/services" element={<ServicesPage />} />
          <Route path="/users" element={<UsersPage />} />
          <Route path="/backup" element={<BackupPage />} />
          <Route path="/audit" element={<AuditPage />} />
          <Route path="/settings" element={<SettingsPage />} />

          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </AppLayout>

      {/* An administrator can force a password change; this blocks until it is done. */}
      <ChangePasswordDialog
        open={Boolean(user.mustChangePassword)}
        forced
        onClose={() => refreshSession()}
      />
    </>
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
