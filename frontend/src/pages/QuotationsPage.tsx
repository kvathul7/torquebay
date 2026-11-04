import {
  Alert, Autocomplete, Box, Button, IconButton, MenuItem, Stack, TextField, Tooltip,
  Typography,
} from '@mui/material'
import AddIcon from '@mui/icons-material/Add'
import PrintIcon from '@mui/icons-material/PrintOutlined'
import WhatsAppIcon from '@mui/icons-material/ChatBubbleOutline'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, errorMessage, openDocument } from '../api/client'
import type {
  Customer, Product, QuotationStatus, QuotationSummary, ServiceCatalogItem, Vehicle,
} from '../api/types'
import { useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { DataTable, type Column } from '../components/DataTable'
import { FormDialog } from '../components/FormDialog'
import { StatusChip } from '../components/StatusChip'
import { ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { useAuth } from '../auth/AuthContext'
import {
  LineItemEditor, TotalsPanel, linesSubtotal, type LineDraft,
} from '../components/LineItemEditor'
import { formatDate, isoToday, money } from '../util/format'

const STATUSES: QuotationStatus[] =
  ['DRAFT', 'SENT', 'APPROVED', 'REJECTED', 'CONVERTED', 'EXPIRED']

export function QuotationsPage() {
  const [statusFilter, setStatusFilter] = useState<QuotationStatus | ''>('')
  const [dialogOpen, setDialogOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [formError, setFormError] = useState('')

  const [customerId, setCustomerId] = useState<number | null>(null)
  const [vehicleId, setVehicleId] = useState<number | null>(null)
  const [quoteDate, setQuoteDate] = useState(isoToday())
  const [validUntil, setValidUntil] = useState('')
  const [discount, setDiscount] = useState('0')
  const [taxPercent, setTaxPercent] = useState('0')
  const [notes, setNotes] = useState('')
  const [terms, setTerms] = useState('')
  const [lines, setLines] = useState<LineDraft[]>([])

  const { items, loading, error, reload } = useApiList<QuotationSummary>('/quotations',
    statusFilter ? { status: statusFilter } : undefined)
  const { items: customers } = useApiList<Customer>('/customers')
  const { items: vehicles } = useApiList<Vehicle>('/vehicles',
    customerId ? { customerId } : undefined, Boolean(customerId))
  const { items: services } = useApiList<ServiceCatalogItem>('/services')
  const { items: products } = useApiList<Product>('/inventory/products')
  const { settings } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()

  const openCreate = () => {
    setCustomerId(null); setVehicleId(null)
    setQuoteDate(isoToday())
    const valid = new Date()
    valid.setDate(valid.getDate() + 15)
    setValidUntil(valid.toISOString().slice(0, 10))
    setDiscount('0')
    setTaxPercent(settings?.taxEnabled ? String(settings.defaultTaxPercent) : '0')
    setNotes(''); setTerms(''); setLines([]); setFormError('')
    setDialogOpen(true)
  }

  const save = async () => {
    setFormError('')
    setBusy(true)
    try {
      const { data } = await api.post('/quotations', {
        customerId, vehicleId,
        quoteDate, validUntil: validUntil || null,
        discountAmount: Number(discount || 0),
        taxPercent: Number(taxPercent || 0),
        notes: notes || null, terms: terms || null,
        items: lines.map((l) => ({
          itemType: l.itemType,
          productId: l.productId,
          serviceId: l.serviceId,
          description: l.description,
          quantity: Number(l.quantity || 1),
          unitPrice: l.unitPrice === '' ? null : Number(l.unitPrice),
        })),
      })
      toast.success(`Quotation ${data.quotationNumber} created.`)
      setDialogOpen(false)
      navigate(`/quotations/${data.id}`)
    } catch (e) {
      setFormError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const columns: Column<QuotationSummary>[] = [
    { key: 'number', label: 'Quotation', value: (q) => q.quotation.quotationNumber,
      render: (q) => (
        <Typography variant="body2" fontWeight={700}>{q.quotation.quotationNumber}</Typography>
      ) },
    { key: 'customer', label: 'Customer', value: (q) => q.customerName,
      render: (q) => q.customerName },
    { key: 'vehicle', label: 'Vehicle', value: (q) => q.registrationNo, hideBelow: 'sm',
      render: (q) => q.registrationNo || '-' },
    { key: 'date', label: 'Date', value: (q) => q.quotation.quoteDate,
      render: (q) => formatDate(q.quotation.quoteDate) },
    { key: 'validUntil', label: 'Valid until', value: (q) => q.quotation.validUntil ?? '',
      hideBelow: 'md', render: (q) => formatDate(q.quotation.validUntil) },
    { key: 'items', label: 'Lines', align: 'right', value: (q) => q.itemCount,
      render: (q) => q.itemCount, hideBelow: 'lg' },
    { key: 'status', label: 'Status', value: (q) => q.quotation.status,
      render: (q) => <StatusChip status={q.quotation.status} /> },
    { key: 'total', label: 'Total', align: 'right', value: (q) => Number(q.quotation.total),
      render: (q) => (
        <Typography variant="body2" fontWeight={700}>{money(q.quotation.total)}</Typography>
      ) },
    { key: 'actions', label: '', align: 'right', sortable: false, width: 90,
      render: (q) => (
        <Stack direction="row" spacing={0.5} justifyContent="flex-end">
          <Tooltip title="Print">
            <IconButton
              size="small"
              onClick={(e) => {
                e.stopPropagation()
                openDocument(`/quotations/${q.quotation.id}/pdf`)
                  .catch((err) => toast.error(errorMessage(err)))
              }}
            >
              <PrintIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="WhatsApp message">
            <IconButton
              size="small"
              onClick={(e) => {
                e.stopPropagation()
                navigate('/marketing', { state: { quotationId: q.quotation.id } })
              }}
            >
              <WhatsAppIcon fontSize="small" />
            </IconButton>
          </Tooltip>
        </Stack>
      ) },
  ]

  if (error) return <ErrorState message={error} onRetry={reload} />

  const subtotal = linesSubtotal(lines)

  return (
    <Box>
      <PageHeader
        title="Quotations"
        subtitle="Price the work before it starts"
        actions={
          <>
            <TextField
              select size="small" value={statusFilter} sx={{ width: 170 }}
              onChange={(e) => setStatusFilter(e.target.value as QuotationStatus | '')}
            >
              <MenuItem value="">All quotations</MenuItem>
              {STATUSES.map((s) => (
                <MenuItem key={s} value={s}>{s.charAt(0) + s.slice(1).toLowerCase()}</MenuItem>
              ))}
            </TextField>
            <Button variant="contained" startIcon={<AddIcon />} onClick={openCreate}>
              New quotation
            </Button>
          </>
        }
      />

      <DataTable
        columns={columns} rows={items} loading={loading}
        getRowKey={(q) => q.quotation.id}
        onRowClick={(q) => navigate(`/quotations/${q.quotation.id}`)}
        initialSort={{ key: 'number', direction: 'desc' }}
        emptyTitle="No quotations yet"
        emptyDescription="A quotation becomes an invoice in one click once the customer approves it."
        emptyAction={<Button variant="contained" onClick={openCreate}>Create a quotation</Button>}
      />

      <FormDialog
        open={dialogOpen}
        title="New quotation"
        onClose={() => setDialogOpen(false)}
        onSubmit={save}
        busy={busy}
        maxWidth="md"
        submitLabel="Create quotation"
        submitDisabled={!customerId || lines.length === 0}
      >
        {formError && <Alert severity="error">{formError}</Alert>}

        <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
          <Autocomplete
            sx={{ flex: 1 }}
            options={customers}
            getOptionLabel={(c) => `${c.name}  -  ${c.phone}`}
            value={customers.find((c) => c.id === customerId) ?? null}
            onChange={(_, value) => { setCustomerId(value?.id ?? null); setVehicleId(null) }}
            renderInput={(params) => <TextField {...params} label="Customer" required autoFocus />}
          />
          <Autocomplete
            sx={{ flex: 1 }}
            options={vehicles}
            disabled={!customerId}
            getOptionLabel={(v) =>
              `${v.registrationNo}  -  ${[v.brand, v.model].filter(Boolean).join(' ')}`}
            value={vehicles.find((v) => v.id === vehicleId) ?? null}
            onChange={(_, value) => setVehicleId(value?.id ?? null)}
            renderInput={(params) => <TextField {...params} label="Vehicle (optional)" />}
          />
        </Stack>

        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Quotation date" type="date" value={quoteDate} fullWidth
            onChange={(e) => setQuoteDate(e.target.value)}
            slotProps={{ inputLabel: { shrink: true } }}
          />
          <TextField
            label="Valid until" type="date" value={validUntil} fullWidth
            onChange={(e) => setValidUntil(e.target.value)}
            slotProps={{ inputLabel: { shrink: true } }}
          />
        </Stack>

        <LineItemEditor
          lines={lines} onChange={setLines} services={services} products={products}
        />

        <TotalsPanel
          subtotal={subtotal}
          discount={discount} onDiscountChange={setDiscount}
          taxPercent={taxPercent} onTaxChange={setTaxPercent}
          taxLabel={settings?.taxLabel ?? 'GST'}
        />

        <TextField
          label="Notes for the customer" value={notes} fullWidth multiline minRows={2}
          onChange={(e) => setNotes(e.target.value)}
        />
        <TextField
          label="Terms and conditions" value={terms} fullWidth multiline minRows={2}
          onChange={(e) => setTerms(e.target.value)}
          helperText="Leave blank to use the default terms from Settings."
        />
      </FormDialog>
    </Box>
  )
}
