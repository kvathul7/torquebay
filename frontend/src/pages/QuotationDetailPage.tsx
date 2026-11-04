import {
  Alert, Box, Button, LinearProgress, MenuItem, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField, Typography,
} from '@mui/material'
import Grid from '@mui/material/Grid2'
import ArrowBackIcon from '@mui/icons-material/ArrowBack'
import PrintIcon from '@mui/icons-material/PrintOutlined'
import ReceiptIcon from '@mui/icons-material/ReceiptLongOutlined'
import WhatsAppIcon from '@mui/icons-material/ChatBubbleOutline'
import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { api, errorMessage, openDocument } from '../api/client'
import type { QuotationDetail, QuotationStatus } from '../api/types'
import { useApiData } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { SectionCard } from '../components/SectionCard'
import { LabelValue } from '../components/LabelValue'
import { StatusChip } from '../components/StatusChip'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { formatDate, money, prettyEnum, quantity } from '../util/format'

const NEXT: Record<string, QuotationStatus[]> = {
  DRAFT: ['SENT', 'APPROVED', 'REJECTED'],
  SENT: ['APPROVED', 'REJECTED', 'EXPIRED'],
  APPROVED: ['REJECTED'],
  REJECTED: ['SENT'],
  EXPIRED: ['SENT'],
  CONVERTED: [],
}

export function QuotationDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const toast = useToast()
  const { data, loading, error, reload } = useApiData<QuotationDetail>(`/quotations/${id}`)
  const [target, setTarget] = useState<QuotationStatus | ''>('')
  const [busy, setBusy] = useState(false)
  const [convertOpen, setConvertOpen] = useState(false)

  if (loading) return <LinearProgress />
  if (error) return <ErrorState message={error} onRetry={reload} />
  if (!data) return null

  const q = data.quotation

  const changeStatus = async () => {
    if (!target) return
    setBusy(true)
    try {
      await api.post(`/quotations/${q.id}/status`, { status: target })
      toast.success(`Marked ${prettyEnum(target).toLowerCase()}.`)
      setTarget('')
      reload()
    } catch (e) {
      toast.error(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const convert = async () => {
    setBusy(true)
    try {
      const { data: invoice } = await api.post(`/invoices/from-quotation/${q.id}`, {})
      toast.success(`Invoice ${invoice.invoiceNumber} raised.`)
      setConvertOpen(false)
      navigate(`/invoices/${invoice.id}`)
    } catch (e) {
      toast.error(errorMessage(e))
      setConvertOpen(false)
    } finally {
      setBusy(false)
    }
  }

  return (
    <Box>
      <PageHeader
        title={q.quotationNumber}
        subtitle={`${data.customer.name}${data.vehicle ? `  -  ${data.vehicle.registrationNo}` : ''}`}
        crumbs={[{ label: 'Quotations', to: '/quotations' }, { label: q.quotationNumber }]}
        actions={
          <>
            <Button startIcon={<ArrowBackIcon />} variant="outlined" size="small"
                    onClick={() => navigate('/quotations')}>
              Back
            </Button>
            <Button
              startIcon={<PrintIcon />} variant="outlined" size="small"
              onClick={() => openDocument(`/quotations/${q.id}/pdf`)
                .catch((e) => toast.error(errorMessage(e)))}
            >
              Print
            </Button>
            <Button
              startIcon={<WhatsAppIcon />} variant="outlined" size="small"
              onClick={() => navigate('/marketing', { state: { quotationId: q.id } })}
            >
              WhatsApp
            </Button>
            {data.convertible && (
              <Button startIcon={<ReceiptIcon />} variant="contained" size="small"
                      onClick={() => setConvertOpen(true)}>
                Convert to invoice
              </Button>
            )}
          </>
        }
      />

      {q.status === 'CONVERTED' && (
        <Alert severity="success" sx={{ mb: 2 }}>
          This quotation has already become an invoice.
        </Alert>
      )}
      {q.status === 'APPROVED' && (
        <Alert severity="info" sx={{ mb: 2 }}>
          Approved by the customer. Convert it to an invoice when the work is done.
        </Alert>
      )}

      <Grid container spacing={2}>
        <Grid size={{ xs: 12, lg: 8 }}>
          <SectionCard title="Line items" subtitle={`${data.items.length} line(s)`}>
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
                    <TableCell>{prettyEnum(item.itemType)}</TableCell>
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
                  <Typography variant="body2">{money(q.subtotal)}</Typography>
                </Stack>
                {Number(q.discountAmount) > 0 && (
                  <Stack direction="row" justifyContent="space-between">
                    <Typography variant="body2" color="text.secondary">Discount</Typography>
                    <Typography variant="body2">- {money(q.discountAmount)}</Typography>
                  </Stack>
                )}
                {Number(q.taxAmount) > 0 && (
                  <Stack direction="row" justifyContent="space-between">
                    <Typography variant="body2" color="text.secondary">
                      Tax at {q.taxPercent}%
                    </Typography>
                    <Typography variant="body2">{money(q.taxAmount)}</Typography>
                  </Stack>
                )}
                <Stack direction="row" justifyContent="space-between" sx={{ pt: 0.75 }}>
                  <Typography variant="subtitle2">Total</Typography>
                  <Typography variant="subtitle2" color="primary.main">
                    {money(q.total)}
                  </Typography>
                </Stack>
              </Stack>
            </Box>
          </SectionCard>

          {(q.terms || q.notes) && (
            <Box sx={{ mt: 2 }}>
              <SectionCard title="Notes and terms">
                <Stack spacing={2}>
                  {q.notes && <LabelValue label="Notes" value={q.notes} />}
                  {q.terms && <LabelValue label="Terms" value={q.terms} />}
                </Stack>
              </SectionCard>
            </Box>
          )}
        </Grid>

        <Grid size={{ xs: 12, lg: 4 }}>
          <SectionCard title="Quotation">
            <Stack spacing={2}>
              <Stack direction="row" spacing={1} alignItems="center">
                <StatusChip status={q.status} size="medium" />
              </Stack>
              <LabelValue label="Number" value={q.quotationNumber} mono />
              <LabelValue label="Date" value={formatDate(q.quoteDate)} />
              <LabelValue label="Valid until" value={formatDate(q.validUntil)} />
              <LabelValue label="Customer" value={data.customer.name} />
              <LabelValue label="Phone" value={data.customer.phone} />
              {data.vehicle && (
                <LabelValue
                  label="Vehicle"
                  value={`${data.vehicle.registrationNo} - ${[data.vehicle.brand, data.vehicle.model].filter(Boolean).join(' ')}`}
                />
              )}

              {(NEXT[q.status] ?? []).length > 0 && (
                <>
                  <TextField
                    select label="Change status" value={target} fullWidth
                    onChange={(e) => setTarget(e.target.value as QuotationStatus)}
                  >
                    {(NEXT[q.status] ?? []).map((s) => (
                      <MenuItem key={s} value={s}>{prettyEnum(s)}</MenuItem>
                    ))}
                  </TextField>
                  <Button variant="contained" disabled={!target || busy} onClick={changeStatus}>
                    Update
                  </Button>
                </>
              )}
            </Stack>
          </SectionCard>
        </Grid>
      </Grid>

      <ConfirmDialog
        open={convertOpen}
        title="Convert to an invoice?"
        message={`Invoice ${data.customer.name} for ${money(q.total)}. Every line on this quotation is copied across, and the quotation is then locked.`}
        confirmLabel="Raise the invoice"
        busy={busy}
        onCancel={() => setConvertOpen(false)}
        onConfirm={convert}
      />
    </Box>
  )
}
