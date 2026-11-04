import {
  Alert, Box, Button, Chip, LinearProgress, MenuItem, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField, Typography,
} from '@mui/material'
import Grid from '@mui/material/Grid2'
import ArrowBackIcon from '@mui/icons-material/ArrowBack'
import PrintIcon from '@mui/icons-material/PrintOutlined'
import PaymentsIcon from '@mui/icons-material/PaymentsOutlined'
import CancelIcon from '@mui/icons-material/CancelOutlined'
import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { api, errorMessage, openDocument } from '../api/client'
import type { InvoiceDetail, PaymentMode } from '../api/types'
import { useApiData, useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { SectionCard } from '../components/SectionCard'
import { LabelValue } from '../components/LabelValue'
import { StatCard } from '../components/StatCard'
import { StatusChip } from '../components/StatusChip'
import { FormDialog } from '../components/FormDialog'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { useAuth } from '../auth/AuthContext'
import { formatDate, isoToday, money, prettyEnum, quantity } from '../util/format'

export function InvoiceDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const toast = useToast()
  const { can } = useAuth()

  const { data, loading, error, reload } = useApiData<InvoiceDetail>(`/invoices/${id}`)
  const { items: modes } =
    useApiList<{ value: PaymentMode; label: string }>('/payments/modes')

  const [payOpen, setPayOpen] = useState(false)
  const [amount, setAmount] = useState('')
  const [mode, setMode] = useState<PaymentMode>('CASH')
  const [payDate, setPayDate] = useState(isoToday())
  const [reference, setReference] = useState('')
  const [payNote, setPayNote] = useState('')
  const [payError, setPayError] = useState('')
  const [busy, setBusy] = useState(false)
  const [cancelOpen, setCancelOpen] = useState(false)

  if (loading) return <LinearProgress />
  if (error) return <ErrorState message={error} onRetry={reload} />
  if (!data) return null

  const inv = data.invoice

  const openPay = () => {
    setAmount(String(inv.balanceDue))
    setMode('CASH')
    setPayDate(isoToday())
    setReference('')
    setPayNote('')
    setPayError('')
    setPayOpen(true)
  }

  const recordPayment = async () => {
    setPayError('')
    setBusy(true)
    try {
      const { data: receipt } = await api.post('/payments', {
        invoiceId: inv.id,
        amount: Number(amount),
        paymentMode: mode,
        paymentDate: payDate,
        referenceNo: reference || null,
        notes: payNote || null,
      })
      toast.success(
        `Receipt ${receipt.payment.receiptNumber} for ${money(receipt.payment.amount)} recorded.`)
      setPayOpen(false)
      reload()
    } catch (e) {
      setPayError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const cancel = async (reason?: string) => {
    setBusy(true)
    try {
      await api.post(`/invoices/${inv.id}/cancel`, { reason: reason ?? null })
      toast.success('Invoice cancelled. Any stock it issued has been returned.')
      setCancelOpen(false)
      reload()
    } catch (e) {
      toast.error(errorMessage(e))
      setCancelOpen(false)
    } finally {
      setBusy(false)
    }
  }

  return (
    <Box>
      <PageHeader
        title={inv.invoiceNumber}
        subtitle={`${data.customer.name}  -  ${formatDate(inv.invoiceDate)}`}
        crumbs={[{ label: 'Invoices', to: '/invoices' }, { label: inv.invoiceNumber }]}
        actions={
          <>
            <Button startIcon={<ArrowBackIcon />} variant="outlined" size="small"
                    onClick={() => navigate('/invoices')}>
              Back
            </Button>
            <Button
              startIcon={<PrintIcon />} variant="outlined" size="small"
              onClick={() => openDocument(`/invoices/${inv.id}/pdf`)
                .catch((e) => toast.error(errorMessage(e)))}
            >
              Print
            </Button>
            {can('deleteFinancialRecords') && inv.status !== 'CANCELLED' && (
              <Button startIcon={<CancelIcon />} variant="outlined" size="small" color="error"
                      onClick={() => setCancelOpen(true)}>
                Cancel
              </Button>
            )}
            {can('recordPayments') && inv.status !== 'PAID' && inv.status !== 'CANCELLED' && (
              <Button startIcon={<PaymentsIcon />} variant="contained" size="small"
                      onClick={openPay}>
                Record payment
              </Button>
            )}
          </>
        }
      />

      {inv.status === 'CANCELLED' && (
        <Alert severity="error" sx={{ mb: 2 }}>
          This invoice is cancelled. Any stock it issued has been returned, and any
          payments taken against it are now unapplied credit on the customer's ledger.
        </Alert>
      )}
      {inv.status === 'PAID' && (
        <Alert severity="success" sx={{ mb: 2 }}>Paid in full.</Alert>
      )}

      <Grid container spacing={2} sx={{ mb: 3 }}>
        <Grid size={{ xs: 6, md: 3 }}>
          <StatCard label="Invoice total" value={money(inv.total)} tone="accent" />
        </Grid>
        <Grid size={{ xs: 6, md: 3 }}>
          <StatCard label="Received" value={money(inv.amountPaid)} tone="success" />
        </Grid>
        <Grid size={{ xs: 6, md: 3 }}>
          <StatCard
            label="Balance due" value={money(inv.balanceDue)}
            tone={Number(inv.balanceDue) > 0 ? 'error' : 'default'}
          />
        </Grid>
        {can('viewReports') && (
          <Grid size={{ xs: 6, md: 3 }}>
            <StatCard
              label="Gross profit" value={money(data.estimatedProfit)}
              hint={`After ${money(inv.costOfParts)} of parts`}
              tone={Number(data.estimatedProfit) >= 0 ? 'success' : 'error'}
            />
          </Grid>
        )}
      </Grid>

      <Grid container spacing={2}>
        <Grid size={{ xs: 12, lg: 8 }}>
          <SectionCard
            title="Line items"
            subtitle={`Parts ${money(data.partsTotal)}  -  Labour and services ${money(data.labourTotal)}`}
          >
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>#</TableCell>
                  <TableCell>Description</TableCell>
                  <TableCell>Type</TableCell>
                  <TableCell align="right">Qty</TableCell>
                  <TableCell align="right">Rate</TableCell>
                  <TableCell align="right">Amount</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {data.items.map((item, index) => (
                  <TableRow key={item.id}>
                    <TableCell>{index + 1}</TableCell>
                    <TableCell>{item.description}</TableCell>
                    <TableCell>
                      <Chip label={prettyEnum(item.itemType)} size="small"
                            sx={{ height: 19, fontSize: '0.64rem' }} />
                    </TableCell>
                    <TableCell align="right">{quantity(item.quantity)}</TableCell>
                    <TableCell align="right">{money(item.unitPrice)}</TableCell>
                    <TableCell align="right">{money(item.lineTotal)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>

            <Box sx={{ mt: 2, maxWidth: 340, ml: 'auto' }}>
              <Stack spacing={0.5}>
                <Stack direction="row" justifyContent="space-between">
                  <Typography variant="body2" color="text.secondary">Subtotal</Typography>
                  <Typography variant="body2">{money(inv.subtotal)}</Typography>
                </Stack>
                {Number(inv.discountAmount) > 0 && (
                  <Stack direction="row" justifyContent="space-between">
                    <Typography variant="body2" color="text.secondary">Discount</Typography>
                    <Typography variant="body2">- {money(inv.discountAmount)}</Typography>
                  </Stack>
                )}
                {Number(inv.taxAmount) > 0 && (
                  <Stack direction="row" justifyContent="space-between">
                    <Typography variant="body2" color="text.secondary">
                      Tax at {inv.taxPercent}%
                    </Typography>
                    <Typography variant="body2">{money(inv.taxAmount)}</Typography>
                  </Stack>
                )}
                <Stack direction="row" justifyContent="space-between" sx={{ pt: 0.75 }}>
                  <Typography variant="subtitle2">Total</Typography>
                  <Typography variant="subtitle2">{money(inv.total)}</Typography>
                </Stack>
                <Stack direction="row" justifyContent="space-between">
                  <Typography variant="body2" color="text.secondary">Paid</Typography>
                  <Typography variant="body2">{money(inv.amountPaid)}</Typography>
                </Stack>
                <Stack direction="row" justifyContent="space-between">
                  <Typography variant="subtitle2">Balance due</Typography>
                  <Typography
                    variant="subtitle2"
                    color={Number(inv.balanceDue) > 0 ? 'error.main' : 'success.main'}
                  >
                    {money(inv.balanceDue)}
                  </Typography>
                </Stack>
              </Stack>
            </Box>
          </SectionCard>

          <Box sx={{ mt: 2 }}>
            <SectionCard
              title="Payments received"
              subtitle={`${data.payments.length} receipt(s)`}
            >
              {data.payments.length === 0 ? (
                <Typography variant="body2" color="text.disabled">
                  Nothing has been received against this invoice yet.
                </Typography>
              ) : (
                <Table size="small">
                  <TableHead>
                    <TableRow>
                      <TableCell>Receipt</TableCell>
                      <TableCell>Date</TableCell>
                      <TableCell>Mode</TableCell>
                      <TableCell>Reference</TableCell>
                      <TableCell align="right">Amount</TableCell>
                      <TableCell align="right">Print</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {data.payments.map((p) => (
                      <TableRow key={p.id}>
                        <TableCell>{p.receiptNumber}</TableCell>
                        <TableCell>{formatDate(p.paymentDate)}</TableCell>
                        <TableCell>{prettyEnum(p.paymentMode)}</TableCell>
                        <TableCell>{p.referenceNo ?? '-'}</TableCell>
                        <TableCell align="right">{money(p.amount)}</TableCell>
                        <TableCell align="right">
                          <Button
                            size="small"
                            onClick={() => openDocument(`/payments/${p.id}/receipt`)
                              .catch((e) => toast.error(errorMessage(e)))}
                          >
                            Receipt
                          </Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </SectionCard>
          </Box>
        </Grid>

        <Grid size={{ xs: 12, lg: 4 }}>
          <SectionCard title="Invoice">
            <Stack spacing={2}>
              <StatusChip status={inv.status} size="medium" />
              <LabelValue label="Number" value={inv.invoiceNumber} mono />
              <LabelValue label="Date" value={formatDate(inv.invoiceDate)} />
              <LabelValue label="Due" value={formatDate(inv.dueDate)} />
              <LabelValue label="Customer" value={data.customer.name} />
              <LabelValue label="Phone" value={data.customer.phone} />
              {data.vehicle && (
                <LabelValue label="Vehicle" value={data.vehicle.registrationNo} mono />
              )}
              {data.jobCard && (
                <Box>
                  <Typography variant="overline" color="text.secondary">Job card</Typography>
                  <Box>
                    <Button size="small" sx={{ pl: 0 }}
                            onClick={() => navigate(`/job-cards/${data.jobCard!.id}`)}>
                      {data.jobCard.jobNumber}
                    </Button>
                  </Box>
                </Box>
              )}
              {inv.stockDeducted && (
                <Chip label="Parts were issued from stock by this invoice"
                      size="small" color="info" variant="outlined" />
              )}
              {inv.notes && <LabelValue label="Notes and terms" value={inv.notes} />}
            </Stack>
          </SectionCard>
        </Grid>
      </Grid>

      <FormDialog
        open={payOpen}
        title={`Record a payment for ${inv.invoiceNumber}`}
        onClose={() => setPayOpen(false)}
        onSubmit={recordPayment}
        busy={busy}
        maxWidth="xs"
        submitLabel="Record payment"
        submitDisabled={!(Number(amount) > 0)}
      >
        {payError && <Alert severity="error">{payError}</Alert>}
        <Alert severity="info">
          Balance outstanding: <strong>{money(inv.balanceDue)}</strong>
        </Alert>
        <TextField
          label="Amount received" value={amount} type="number" required autoFocus fullWidth
          onChange={(e) => setAmount(e.target.value)}
        />
        <TextField
          select label="Payment mode" value={mode} fullWidth
          onChange={(e) => setMode(e.target.value as PaymentMode)}
        >
          {modes.map((m) => <MenuItem key={m.value} value={m.value}>{m.label}</MenuItem>)}
        </TextField>
        <TextField
          label="Date" type="date" value={payDate} fullWidth
          onChange={(e) => setPayDate(e.target.value)}
          slotProps={{ inputLabel: { shrink: true }, htmlInput: { max: isoToday() } }}
        />
        <TextField
          label="Reference (UPI id, cheque number)" value={reference} fullWidth
          onChange={(e) => setReference(e.target.value)}
        />
        <TextField
          label="Note" value={payNote} fullWidth
          onChange={(e) => setPayNote(e.target.value)}
        />
      </FormDialog>

      <ConfirmDialog
        open={cancelOpen}
        title="Cancel this invoice?"
        message={`${inv.invoiceNumber} will be marked cancelled. Any stock it issued is returned, and any payments already taken stay on record as unapplied credit for ${data.customer.name}.`}
        confirmLabel="Cancel the invoice"
        destructive
        busy={busy}
        reasonLabel="Reason (goes on the audit trail)"
        onCancel={() => setCancelOpen(false)}
        onConfirm={cancel}
      />
    </Box>
  )
}
