import {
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
