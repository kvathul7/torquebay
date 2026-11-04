import {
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
      minHeight: '100vh', display: 'flex', p: 3, overflowY: 'auto',
      background: 'radial-gradient(1100px 520px at 18% -10%, rgba(255,107,26,0.14), transparent 60%), #0E1013',
    }}>
      <Card sx={{ width: '100%', maxWidth: 420, m: 'auto' }}>
        <CardContent sx={{ p: 4 }}>
          <Stack spacing={3}>
            <Stack spacing={2} alignItems="center" textAlign="center">
              <Logo size={56} showText={false} />
              <Box>
                <Typography variant="h5">TorqueBay</Typography>
                <Typography variant="body2" color="text.secondary">
                  Workshop Management
                </Typography>
                <Typography variant="caption" color="text.disabled">
                  Run the whole workshop from one screen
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
