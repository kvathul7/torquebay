import {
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
