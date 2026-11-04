import {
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
