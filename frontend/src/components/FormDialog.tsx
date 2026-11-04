import {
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
