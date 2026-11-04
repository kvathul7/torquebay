import {
  Alert, Autocomplete, Box, Button, Chip, IconButton, MenuItem, Stack, TextField, Tooltip, Typography,
} from '@mui/material'
import Grid from '@mui/material/Grid2'
import AddIcon from '@mui/icons-material/Add'
import PrintIcon from '@mui/icons-material/PrintOutlined'
import DeleteIcon from '@mui/icons-material/DeleteOutline'
import { useState } from 'react'
import { api, errorMessage, openDocument } from '../api/client'
import type {
  Customer, InvoiceSummary, JobCardSummary, Payment, PaymentMode,
} from '../api/types'
import { useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { DataTable, type Column } from '../components/DataTable'
import { FormDialog } from '../components/FormDialog'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { StatCard } from '../components/StatCard'
import { ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { useAuth } from '../auth/AuthContext'
import { formatDate, isoMonthStart, isoToday, money, prettyEnum } from '../util/format'

export function PaymentsPage() {
  const [from, setFrom] = useState(isoMonthStart())
  const [to, setTo] = useState(isoToday())

  const [dialogOpen, setDialogOpen] = useState(false)
  const [invoiceId, setInvoiceId] = useState<number | null>(null)
  const [customerId, setCustomerId] = useState<number | null>(null)
  const [jobCardId, setJobCardId] = useState<number | null>(null)
  const [amount, setAmount] = useState('')
  const [mode, setMode] = useState<PaymentMode>('CASH')
  const [payDate, setPayDate] = useState(isoToday())
  const [reference, setReference] = useState('')
  const [note, setNote] = useState('')
  const [formError, setFormError] = useState('')
  const [busy, setBusy] = useState(false)
  const [deleting, setDeleting] = useState<Payment | null>(null)

  const { items, loading, error, reload } = useApiList<Payment>('/payments', { from, to })
  const { items: customers } = useApiList<Customer>('/customers')
  const { items: outstanding } = useApiList<InvoiceSummary>('/invoices/outstanding')
  const { items: jobs } = useApiList<JobCardSummary>('/job-cards')
  const { items: modes } = useApiList<{ value: PaymentMode; label: string }>('/payments/modes')
  const toast = useToast()
  const { can } = useAuth()

  const customerName = (id: number) => customers.find((c) => c.id === id)?.name ?? `#${id}`

  const openCreate = () => {
    setInvoiceId(null); setCustomerId(null); setJobCardId(null)
    setAmount(''); setMode('CASH'); setPayDate(isoToday())
    setReference(''); setNote(''); setFormError('')
    setDialogOpen(true)
  }

  const save = async () => {
    setFormError('')
    setBusy(true)
    try {
      const { data } = await api.post('/payments', {
        invoiceId, customerId, jobCardId,
        amount: Number(amount),
        paymentMode: mode,
        paymentDate: payDate,
        referenceNo: reference || null,
        notes: note || null,
      })
      toast.success(`Receipt ${data.payment.receiptNumber} recorded.`)
      setDialogOpen(false)
      reload()
    } catch (e) {
      setFormError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const remove = async (reason?: string) => {
    if (!deleting) return
    setBusy(true)
    try {
      await api.delete(`/payments/${deleting.id}`, { data: { reason: reason ?? null } })
      toast.success('Receipt removed. The invoice balance has been recalculated.')
      setDeleting(null)
      reload()
    } catch (e) {
      toast.error(errorMessage(e))
      setDeleting(null)
    } finally {
      setBusy(false)
    }
  }

  const total = items.reduce((sum, p) => sum + Number(p.amount), 0)
  const byMode = modes.map((m) => ({
    label: m.label,
    total: items.filter((p) => p.paymentMode === m.value)
      .reduce((sum, p) => sum + Number(p.amount), 0),
  })).filter((r) => r.total > 0)

  const columns: Column<Payment>[] = [
    { key: 'receipt', label: 'Receipt', value: (p) => p.receiptNumber,
      render: (p) => (
        <Typography variant="body2" fontWeight={700}>{p.receiptNumber}</Typography>
      ) },
    { key: 'date', label: 'Date', value: (p) => p.paymentDate,
      render: (p) => formatDate(p.paymentDate) },
    { key: 'customer', label: 'Customer', value: (p) => customerName(p.customerId),
      render: (p) => customerName(p.customerId) },
    { key: 'mode', label: 'Mode', value: (p) => p.paymentMode,
      render: (p) => prettyEnum(p.paymentMode) },
    { key: 'reference', label: 'Reference', value: (p) => p.referenceNo ?? '',
      render: (p) => p.referenceNo ?? '-', hideBelow: 'md' },
    { key: 'type', label: 'Applied to', value: (p) => (p.advance ? 'advance' : 'invoice'),
      render: (p) => p.advance
        ? <Chip label="Advance" size="small" color="info" sx={{ height: 20 }} />
        : <Typography variant="caption">Invoice</Typography> },
    { key: 'amount', label: 'Amount', align: 'right', value: (p) => Number(p.amount),
      render: (p) => (
        <Typography variant="body2" fontWeight={700}>{money(p.amount)}</Typography>
      ) },
    { key: 'actions', label: '', align: 'right', sortable: false, width: 86,
      render: (p) => (
        <Stack direction="row" spacing={0.5} justifyContent="flex-end">
          <Tooltip title="Print receipt">
            <IconButton
              size="small"
              onClick={() => openDocument(`/payments/${p.id}/receipt`)
                .catch((e) => toast.error(errorMessage(e)))}
            >
              <PrintIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          {can('deleteFinancialRecords') && (
            <Tooltip title="Remove receipt">
              <IconButton size="small" color="error" onClick={() => setDeleting(p)}>
                <DeleteIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          )}
        </Stack>
      ) },
  ]

  if (error) return <ErrorState message={error} onRetry={reload} />

  return (
    <Box>
      <PageHeader
        title="Payments"
        subtitle="Money received, receipt by receipt"
        actions={
          <>
            <TextField
              label="From" type="date" size="small" value={from} sx={{ width: 150 }}
              onChange={(e) => setFrom(e.target.value)}
              slotProps={{ inputLabel: { shrink: true } }}
            />
            <TextField
              label="To" type="date" size="small" value={to} sx={{ width: 150 }}
              onChange={(e) => setTo(e.target.value)}
              slotProps={{ inputLabel: { shrink: true } }}
            />
            <Button variant="contained" startIcon={<AddIcon />} onClick={openCreate}>
              Record payment
            </Button>
          </>
        }
      />

      <Grid container spacing={2} sx={{ mb: 3 }}>
        <Grid size={{ xs: 12, sm: 6, md: 3 }}>
          <StatCard label="Collected in this period" value={money(total)} tone="success"
                    hint={`${items.length} receipt(s)`} />
        </Grid>
        {byMode.slice(0, 3).map((r) => (
          <Grid key={r.label} size={{ xs: 12, sm: 6, md: 3 }}>
            <StatCard label={r.label} value={money(r.total)} />
          </Grid>
        ))}
      </Grid>

      <DataTable
        columns={columns} rows={items} loading={loading}
        getRowKey={(p) => p.id}
        initialSort={{ key: 'date', direction: 'desc' }}
        emptyTitle="No payments in this period"
        emptyDescription="Widen the date range, or record a payment."
      />

      <FormDialog
        open={dialogOpen}
        title="Record a payment"
        onClose={() => setDialogOpen(false)}
        onSubmit={save}
        busy={busy}
        submitLabel="Record payment"
        submitDisabled={!(Number(amount) > 0) || (!invoiceId && !customerId && !jobCardId)}
      >
        {formError && <Alert severity="error">{formError}</Alert>}
        <Alert severity="info">
          Pick an invoice to settle it, or leave the invoice blank to take an advance
          against a job card. An advance is applied automatically when the invoice is raised.
        </Alert>

        <Autocomplete
          options={outstanding}
          getOptionLabel={(i) =>
            `${i.invoice.invoiceNumber}  -  ${i.customerName}  -  ${money(i.invoice.balanceDue)} due`}
          value={outstanding.find((i) => i.invoice.id === invoiceId) ?? null}
          onChange={(_, value) => {
            setInvoiceId(value?.invoice.id ?? null)
            if (value) {
              setCustomerId(null)
              setJobCardId(null)
              setAmount(String(value.invoice.balanceDue))
            }
          }}
          renderInput={(params) => (
            <TextField {...params} label="Against invoice" autoFocus />
          )}
        />

        {!invoiceId && (
          <>
            <Autocomplete
              options={jobs.filter((j) => !j.invoiced)}
              getOptionLabel={(j) =>
                `${j.jobCard.jobNumber}  -  ${j.registrationNo}  -  ${j.customerName}`}
              value={jobs.find((j) => j.jobCard.id === jobCardId) ?? null}
              onChange={(_, value) => {
                setJobCardId(value?.jobCard.id ?? null)
                if (value) setCustomerId(value.jobCard.customerId)
              }}
              renderInput={(params) => (
                <TextField {...params} label="Advance against job card" />
              )}
            />
            <Autocomplete
              options={customers}
              getOptionLabel={(c) => `${c.name}  -  ${c.phone}`}
              value={customers.find((c) => c.id === customerId) ?? null}
              onChange={(_, value) => setCustomerId(value?.id ?? null)}
              renderInput={(params) => (
                <TextField {...params} label="Customer"
                           helperText="Required for an advance with no job card." />
              )}
            />
          </>
        )}

        <TextField
          label="Amount" value={amount} type="number" required fullWidth
          onChange={(e) => setAmount(e.target.value)}
        />
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            select label="Mode" value={mode} fullWidth
            onChange={(e) => setMode(e.target.value as PaymentMode)}
          >
            {modes.map((m) => <MenuItem key={m.value} value={m.value}>{m.label}</MenuItem>)}
          </TextField>
          <TextField
            label="Date" type="date" value={payDate} fullWidth
            onChange={(e) => setPayDate(e.target.value)}
            slotProps={{ inputLabel: { shrink: true }, htmlInput: { max: isoToday() } }}
          />
        </Stack>
        <TextField
          label="Reference" value={reference} fullWidth
          onChange={(e) => setReference(e.target.value)}
          helperText="UPI transaction id, cheque number, card last four digits."
        />
        <TextField
          label="Note" value={note} fullWidth
          onChange={(e) => setNote(e.target.value)}
        />
      </FormDialog>

      <ConfirmDialog
        open={Boolean(deleting)}
        title="Remove this receipt?"
        message={deleting
          ? `Receipt ${deleting.receiptNumber} for ${money(deleting.amount)} will be deleted and the invoice balance recalculated. The audit trail keeps a permanent record of the removal.`
          : ''}
        confirmLabel="Remove receipt"
        destructive busy={busy}
        reasonLabel="Reason"
        onCancel={() => setDeleting(null)}
        onConfirm={remove}
      />
    </Box>
  )
}
