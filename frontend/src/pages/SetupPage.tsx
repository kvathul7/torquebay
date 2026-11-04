import {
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
    businessName: '',
    businessPhone: '',
    businessEmail: '',
    businessAddress: '',
    fullName: '',
    username: '',
    password: '',
    repeatPassword: '',
    invoicePrefix: 'INV',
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
        invoicePrefix: form.invoicePrefix.trim() || 'INV',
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
      minHeight: '100vh', display: 'flex', p: 3, overflowY: 'auto',
      background: 'radial-gradient(1100px 520px at 80% -10%, rgba(255,107,26,0.14), transparent 60%), #0E1013',
    }}>
      <Card sx={{ width: '100%', maxWidth: 580, m: 'auto' }}>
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
                  helperText="Invoices will be numbered like INV0001."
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
