import {
  Alert, Box, Button, Divider, FormControlLabel, LinearProgress, MenuItem, Stack, Switch, Tab, Tabs, TextField, Typography,
} from '@mui/material'
import Grid from '@mui/material/Grid2'
import SaveIcon from '@mui/icons-material/SaveOutlined'
import { useEffect, useState } from 'react'
import { api, errorMessage } from '../api/client'
import { useApiData } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { SectionCard } from '../components/SectionCard'
import { LabelValue } from '../components/LabelValue'
import { ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { useAuth } from '../auth/AuthContext'
import { formatDate } from '../util/format'

const SEQUENCES = [
  { key: 'INVOICE', label: 'Invoices' },
  { key: 'JOB_CARD', label: 'Job cards' },
  { key: 'QUOTATION', label: 'Quotations' },
  { key: 'RECEIPT', label: 'Receipts' },
  { key: 'PURCHASE', label: 'Purchases' },
]

const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June',
                'July', 'August', 'September', 'October', 'November', 'December']

export function SettingsPage() {
  const [tab, setTab] = useState(0)
  const [values, setValues] = useState<Record<string, string>>({})
  const [busy, setBusy] = useState(false)
  const [saveError, setSaveError] = useState('')

  const [seqKey, setSeqKey] = useState('INVOICE')
  const [seqNext, setSeqNext] = useState('')
  const [seqPrefix, setSeqPrefix] = useState('')

  const { data: all, loading, error, reload } = useApiData<Record<string, string>>('/settings')
  const { data: summary, reload: reloadSummary } =
    useApiData<Record<string, unknown>>('/settings/summary')
  const { refreshSettings } = useAuth()
  const toast = useToast()

  useEffect(() => {
    if (all) setValues(all)
  }, [all])

  const set = (key: string) => (value: string) =>
    setValues((v) => ({ ...v, [key]: value }))

  const save = async () => {
    setSaveError('')
    setBusy(true)
    try {
      await api.put('/settings', values)
      toast.success('Settings saved.')
      reload()
      reloadSummary()
      refreshSettings()
    } catch (e) {
      setSaveError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const saveNumbering = async () => {
    setBusy(true)
    try {
      const { data } = await api.post('/settings/numbering', {
        sequenceKey: seqKey,
        nextValue: Number(seqNext),
        prefix: seqPrefix || null,
        padWidth: 4,
      })
      toast.success(`The next ${seqKey.toLowerCase().replace('_', ' ')} will be ${data.nextNumber}.`)
      setSeqNext('')
      reloadSummary()
    } catch (e) {
      toast.error(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  if (loading) return <LinearProgress />
  if (error) return <ErrorState message={error} onRetry={reload} />

  const field = (key: string, label: string, props: Record<string, unknown> = {}) => (
    <TextField
      label={label}
      value={values[key] ?? ''}
      onChange={(e) => set(key)(e.target.value)}
      fullWidth
      {...props}
    />
  )

  const toggle = (key: string, label: string, hint?: string) => (
    <FormControlLabel
      control={
        <Switch
          checked={values[key] === 'true'}
          onChange={(e) => set(key)(String(e.target.checked))}
        />
      }
      label={
        <Stack>
          <Typography variant="body2">{label}</Typography>
          {hint && (
            <Typography variant="caption" color="text.secondary">{hint}</Typography>
          )}
        </Stack>
      }
    />
  )

  return (
    <Box>
      <PageHeader
        title="Settings"
        subtitle="Business details, billing rules and how the application behaves"
        actions={
          <Button variant="contained" startIcon={<SaveIcon />} onClick={save} disabled={busy}>
            {busy ? 'Saving...' : 'Save changes'}
          </Button>
        }
      />

      {saveError && <Alert severity="error" sx={{ mb: 2 }}>{saveError}</Alert>}

      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2 }}>
        <Tab label="Business" />
        <Tab label="Billing and tax" />
        <Tab label="Numbering" />
        <Tab label="Backups and theme" />
        <Tab label="About this installation" />
      </Tabs>

      {tab === 0 && (
        <Grid container spacing={2}>
          <Grid size={{ xs: 12, lg: 8 }}>
            <SectionCard title="Business details"
                         subtitle="These appear on every printed document">
              <Stack spacing={2}>
                {field('business.name', 'Business name', { required: true })}
                {field('business.tagline', 'Tagline')}
                {field('business.address', 'Address', { multiline: true, minRows: 2 })}
                <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
                  {field('business.phone', 'Phone')}
                  {field('business.email', 'Email')}
                </Stack>
                {field('business.gstin', 'GSTIN', {
                  helperText: 'Printed on invoices when set.',
                })}
              </Stack>
            </SectionCard>
          </Grid>
          <Grid size={{ xs: 12, lg: 4 }}>
            <SectionCard title="Locale">
              <Stack spacing={2}>
                {field('locale.currencySymbol', 'Currency symbol on printed documents', {
                  helperText:
                    'PDF fonts cannot render the rupee sign, so printed documents use this text. '
                    + 'The screen always shows the real symbol.',
                })}
                <TextField
                  select label="Date format" value={values['locale.dateFormat'] ?? 'DD-MM-YYYY'}
                  onChange={(e) => set('locale.dateFormat')(e.target.value)} fullWidth
                >
                  <MenuItem value="DD-MM-YYYY">DD-MM-YYYY</MenuItem>
                </TextField>
                <TextField
                  select label="Financial year starts"
                  value={values['finance.yearStartMonth'] ?? '4'}
                  onChange={(e) => set('finance.yearStartMonth')(e.target.value)} fullWidth
                  helperText="April is standard in India."
                >
                  {MONTHS.map((m, i) => (
                    <MenuItem key={m} value={String(i + 1)}>{m}</MenuItem>
                  ))}
                </TextField>
              </Stack>
            </SectionCard>
          </Grid>
        </Grid>
      )}

      {tab === 1 && (
        <Grid container spacing={2}>
          <Grid size={{ xs: 12, lg: 6 }}>
            <SectionCard title="Tax">
              <Stack spacing={2}>
                {toggle('tax.enabled', 'Charge tax on quotations and invoices',
                  'Turn this off if you bill without GST.')}
                {field('tax.label', 'What to call it', { helperText: 'Printed as the tax line label.' })}
                {field('tax.defaultPercent', 'Default percentage', { type: 'number' })}
                <Alert severity="info">
                  Tax is always calculated after the discount, which is how Indian GST
                  invoices are drawn up.
                </Alert>
              </Stack>
            </SectionCard>
          </Grid>
          <Grid size={{ xs: 12, lg: 6 }}>
            <SectionCard title="Documents">
              <Stack spacing={2}>
                {field('invoice.prefix', 'Invoice number prefix')}
                {field('invoice.terms', 'Default invoice terms',
                  { multiline: true, minRows: 3 })}
                {field('quotation.validDays', 'Quotations valid for (days)', { type: 'number' })}
                {field('quotation.terms', 'Default quotation terms',
                  { multiline: true, minRows: 3 })}
              </Stack>
            </SectionCard>
          </Grid>
        </Grid>
      )}

      {tab === 2 && (
        <Grid container spacing={2}>
          <Grid size={{ xs: 12, lg: 6 }}>
            <SectionCard
              title="Document numbering"
              subtitle="Align the application with your old paper books"
            >
              <Stack spacing={2}>
                <Alert severity="warning">
                  Set the next number carefully. Numbers are never reused, and lowering
                  this could collide with a document you have already issued.
                </Alert>
                <TextField
                  select label="Document type" value={seqKey} fullWidth
                  onChange={(e) => setSeqKey(e.target.value)}
                >
                  {SEQUENCES.map((s) => (
                    <MenuItem key={s.key} value={s.key}>{s.label}</MenuItem>
                  ))}
                </TextField>
                <TextField
                  label="Next number" value={seqNext} type="number" fullWidth
                  onChange={(e) => setSeqNext(e.target.value)}
                />
                <TextField
                  label="Prefix" value={seqPrefix} fullWidth
                  onChange={(e) => setSeqPrefix(e.target.value.toUpperCase())}
                  helperText="Leave blank to keep the current prefix."
                />
                <Button
                  variant="contained" onClick={saveNumbering}
                  disabled={busy || !(Number(seqNext) >= 1)}
                >
                  Set numbering
                </Button>
              </Stack>
            </SectionCard>
          </Grid>
          <Grid size={{ xs: 12, lg: 6 }}>
            <SectionCard title="Next numbers">
              <Stack spacing={2}>
                <LabelValue label="Next invoice"
                            value={String(summary?.nextInvoiceNumber ?? '-')} mono />
                <LabelValue label="Next job card"
                            value={String(summary?.nextJobNumber ?? '-')} mono />
                <LabelValue label="Next quotation"
                            value={String(summary?.nextQuotationNumber ?? '-')} mono />
                <LabelValue label="Next receipt"
                            value={String(summary?.nextReceiptNumber ?? '-')} mono />
              </Stack>
            </SectionCard>
          </Grid>
        </Grid>
      )}

      {tab === 3 && (
        <Grid container spacing={2}>
          <Grid size={{ xs: 12, lg: 6 }}>
            <SectionCard title="Automatic backups">
              <Stack spacing={2}>
                {toggle('backup.autoEnabled', 'Back up automatically every day',
                  'Runs at 9:30 PM, and catches up if the PC was off.')}
                {field('backup.retentionDays', 'Keep automatic backups for (days)',
                  { type: 'number',
                    helperText: 'Manual backups are never deleted automatically.' })}
                <Divider />
                <LabelValue
                  label="Last backup"
                  value={values['backup.lastRunAt']
                    ? formatDate(values['backup.lastRunAt'])
                    : 'Not yet taken'}
                />
                <Button variant="outlined" href="/backup">Open backup and restore</Button>
              </Stack>
            </SectionCard>
          </Grid>
          <Grid size={{ xs: 12, lg: 6 }}>
            <SectionCard title="Appearance">
              <Stack spacing={2}>
                <TextField
                  select label="Theme" value={values['theme.mode'] ?? 'dark'}
                  onChange={(e) => set('theme.mode')(e.target.value)} fullWidth
                  helperText="The workshop interface is designed for the dark theme."
                >
                  <MenuItem value="dark">Dark (recommended)</MenuItem>
                </TextField>
                {field('theme.accent', 'Accent colour',
                  { helperText: 'Used for primary actions and highlights.' })}
              </Stack>
            </SectionCard>
          </Grid>
        </Grid>
      )}

      {tab === 4 && (
        <Grid container spacing={2}>
          <Grid size={{ xs: 12, lg: 7 }}>
            <SectionCard title="This installation">
              <Stack spacing={2}>
                <LabelValue label="Application" value="TorqueBay 1.0.0" />
                <LabelValue label="Business name"
                            value={String(summary?.businessName ?? '-')} />
                <LabelValue
                  label="Financial year"
                  value={`${formatDate(String(summary?.financialYearStart ?? ''))} to ${formatDate(String(summary?.financialYearEnd ?? ''))}`}
                />
                <Divider />
                <LabelValue
                  label="Where your business data is stored"
                  value={String(summary?.dataDirectory ?? '-')}
                  mono
                />
                <Alert severity="info">
                  Your database, photographs, generated PDFs and backups all live in that
                  folder, which is deliberately outside the installation directory. Updating
                  or reinstalling the application never touches it.
                </Alert>
                <Alert severity="warning">
                  Keep a copy of that folder on a pen drive or in cloud storage. It is the
                  only copy of your business records.
                </Alert>
              </Stack>
            </SectionCard>
          </Grid>
        </Grid>
      )}
    </Box>
  )
}
