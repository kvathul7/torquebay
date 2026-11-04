import { Alert, TextField } from '@mui/material'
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
