"""Generates quotation, invoice and payment pages, plus the shared line-item editor."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent / "frontend"

FILES = {}

FILES["src/components/LineItemEditor.tsx"] = '''import {
  Autocomplete, Box, Button, Divider, IconButton, MenuItem, Stack, TextField, Typography,
} from '@mui/material'
import DeleteIcon from '@mui/icons-material/DeleteOutline'
import type { LineItemType, Product, ServiceCatalogItem } from '../api/types'
import { money, quantity } from '../util/format'

export interface LineDraft {
  itemType: LineItemType
  productId: number | null
  serviceId: number | null
  description: string
  quantity: string
  unitPrice: string
}

export const BLANK_LINE: LineDraft = {
  itemType: 'OTHER', productId: null, serviceId: null,
  description: '', quantity: '1', unitPrice: '',
}

export function lineTotal(line: LineDraft): number {
  return Number(line.quantity || 1) * Number(line.unitPrice || 0)
}

export function linesSubtotal(lines: LineDraft[]): number {
  return lines.reduce((sum, l) => sum + lineTotal(l), 0)
}

/**
 * The quotation and invoice line editor. Picking from the service catalogue or
 * the parts list fills in the description and price, which is how a counter
 * builds a bill quickly without mistyping rates.
 */
export function LineItemEditor({ lines, onChange, services, products, disabled }: {
  lines: LineDraft[]
  onChange: (lines: LineDraft[]) => void
  services: ServiceCatalogItem[]
  products: Product[]
  disabled?: boolean
}) {
  const update = (index: number, patch: Partial<LineDraft>) =>
    onChange(lines.map((l, i) => (i === index ? { ...l, ...patch } : l)))

  const remove = (index: number) => onChange(lines.filter((_, i) => i !== index))

  const addService = (s: ServiceCatalogItem) => onChange([...lines, {
    itemType: 'SERVICE', productId: null, serviceId: s.id,
    description: s.name, quantity: '1', unitPrice: String(s.defaultPrice),
  }])

  const addProduct = (p: Product) => onChange([...lines, {
    itemType: 'PART', productId: p.id, serviceId: null,
    description: p.name, quantity: '1', unitPrice: String(p.sellingPrice),
  }])

  return (
    <Stack spacing={2}>
      <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
        <Autocomplete
          sx={{ flex: 1 }}
          disabled={disabled}
          options={services.filter((s) => s.active)}
          groupBy={(s) => s.category ?? 'Other'}
          getOptionLabel={(s) => `${s.name}  -  ${money(s.defaultPrice)}`}
          value={null}
          blurOnSelect
          onChange={(_, value) => value && addService(value)}
          renderInput={(params) => <TextField {...params} label="Add a service" />}
        />
        <Autocomplete
          sx={{ flex: 1 }}
          disabled={disabled}
          options={products.filter((p) => p.active)}
          getOptionLabel={(p) =>
            `${p.name} (${p.sku})  -  ${money(p.sellingPrice)}  -  ${quantity(p.stockQuantity)} ${p.unit} in stock`}
          value={null}
          blurOnSelect
          onChange={(_, value) => value && addProduct(value)}
          renderInput={(params) => <TextField {...params} label="Add a part from stock" />}
        />
      </Stack>

      <Divider />

      {lines.length === 0 ? (
        <Typography variant="body2" color="text.disabled" sx={{ py: 1 }}>
          No lines yet. Pick a service or a part above, or add a free-text line.
        </Typography>
      ) : (
        <Stack spacing={1}>
          {lines.map((line, index) => (
            <Stack key={index} direction={{ xs: 'column', md: 'row' }} spacing={1}
                   alignItems={{ md: 'flex-start' }}>
              <TextField
                select label="Type" value={line.itemType} sx={{ width: { xs: '100%', md: 116 } }}
                disabled={disabled}
                onChange={(e) => update(index, { itemType: e.target.value as LineItemType })}
              >
                <MenuItem value="SERVICE">Service</MenuItem>
                <MenuItem value="PART">Part</MenuItem>
                <MenuItem value="LABOUR">Labour</MenuItem>
                <MenuItem value="OTHER">Other</MenuItem>
              </TextField>
              <TextField
                label="Description" value={line.description} sx={{ flex: 1 }} disabled={disabled}
                onChange={(e) => update(index, { description: e.target.value })}
              />
              <TextField
                label="Qty" value={line.quantity} type="number"
                sx={{ width: { xs: '100%', md: 86 } }} disabled={disabled}
                onChange={(e) => update(index, { quantity: e.target.value })}
              />
              <TextField
                label="Rate" value={line.unitPrice} type="number"
                sx={{ width: { xs: '100%', md: 120 } }} disabled={disabled}
                onChange={(e) => update(index, { unitPrice: e.target.value })}
              />
              <Box sx={{ width: { xs: '100%', md: 116 }, pt: { md: 1 } }}>
                <Typography variant="body2" align="right" fontWeight={600}>
                  {money(lineTotal(line))}
                </Typography>
              </Box>
              {!disabled && (
                <IconButton onClick={() => remove(index)} sx={{ mt: { md: 0.25 } }}>
                  <DeleteIcon fontSize="small" />
                </IconButton>
              )}
            </Stack>
          ))}
        </Stack>
      )}

      {!disabled && (
        <Button size="small" sx={{ alignSelf: 'flex-start' }}
                onClick={() => onChange([...lines, { ...BLANK_LINE }])}>
          Add a free-text line
        </Button>
      )}
    </Stack>
  )
}

/** The subtotal / discount / tax / total block shared by both documents. */
export function TotalsPanel({
  subtotal, discount, taxPercent, taxLabel, onDiscountChange, onTaxChange,
  paid, balance, disabled,
}: {
  subtotal: number
  discount: string
  taxPercent: string
  taxLabel: string
  onDiscountChange?: (value: string) => void
  onTaxChange?: (value: string) => void
  paid?: number
  balance?: number
  disabled?: boolean
}) {
  const discountValue = Number(discount || 0)
  const taxable = Math.max(subtotal - discountValue, 0)
  const taxValue = taxable * Number(taxPercent || 0) / 100
  const total = taxable + taxValue

  const row = (label: string, value: string, strong?: boolean) => (
    <Stack direction="row" justifyContent="space-between" sx={{ py: 0.4 }}>
      <Typography variant="body2" color={strong ? 'text.primary' : 'text.secondary'}
                  fontWeight={strong ? 700 : 400}>
        {label}
      </Typography>
      <Typography variant="body2" fontWeight={strong ? 700 : 500}>{value}</Typography>
    </Stack>
  )

  return (
    <Stack spacing={1.5}>
      {onDiscountChange && (
        <Stack direction="row" spacing={2}>
          <TextField
            label="Discount" value={discount} type="number" fullWidth disabled={disabled}
            onChange={(e) => onDiscountChange(e.target.value)}
            helperText="Applied before tax."
          />
          {onTaxChange && (
            <TextField
              label={`${taxLabel} %`} value={taxPercent} type="number" fullWidth
              disabled={disabled}
              onChange={(e) => onTaxChange(e.target.value)}
            />
          )}
        </Stack>
      )}
      <Divider />
      <Box>
        {row('Subtotal', money(subtotal))}
        {discountValue > 0 && row('Discount', `- ${money(discountValue)}`)}
        {Number(taxPercent) > 0 && row(`${taxLabel} at ${taxPercent}%`, money(taxValue))}
        {row('Total', money(total), true)}
        {paid !== undefined && row('Paid', money(paid))}
        {balance !== undefined && row('Balance due', money(balance), true)}
      </Box>
    </Stack>
  )
}
'''

FILES["src/pages/QuotationsPage.tsx"] = '''import {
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
'''

FILES["src/pages/QuotationDetailPage.tsx"] = '''import {
  Alert, Box, Button, Grid, LinearProgress, MenuItem, Stack, Table, TableBody,
  TableCell, TableHead, TableRow, TextField, Typography,
} from '@mui/material'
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
'''

FILES["src/pages/InvoicesPage.tsx"] = '''import {
  Alert, Autocomplete, Box, Button, Chip, FormControlLabel, Grid, IconButton, MenuItem,
  Stack, Switch, TextField, Tooltip, Typography,
} from '@mui/material'
import AddIcon from '@mui/icons-material/Add'
import PrintIcon from '@mui/icons-material/PrintOutlined'
import { useEffect, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { api, errorMessage, openDocument } from '../api/client'
import type {
  Customer, InvoiceStatus, InvoiceSummary, JobCardSummary, Product,
  ServiceCatalogItem, Vehicle,
} from '../api/types'
import { useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { DataTable, type Column } from '../components/DataTable'
import { SearchField } from '../components/SearchField'
import { FormDialog } from '../components/FormDialog'
import { StatCard } from '../components/StatCard'
import { StatusChip } from '../components/StatusChip'
import { ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { useAuth } from '../auth/AuthContext'
import {
  LineItemEditor, TotalsPanel, linesSubtotal, type LineDraft,
} from '../components/LineItemEditor'
import { formatDate, isoToday, money } from '../util/format'

const STATUSES: InvoiceStatus[] = ['UNPAID', 'PARTIALLY_PAID', 'PAID', 'CANCELLED']

interface PrefillState {
  prefillJobCardId?: number
  prefillCustomerId?: number
  prefillVehicleId?: number
}

export function InvoicesPage() {
  const [query, setQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState<InvoiceStatus | ''>('')
  const [dialogOpen, setDialogOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [formError, setFormError] = useState('')

  const [customerId, setCustomerId] = useState<number | null>(null)
  const [vehicleId, setVehicleId] = useState<number | null>(null)
  const [jobCardId, setJobCardId] = useState<number | null>(null)
  const [invoiceDate, setInvoiceDate] = useState(isoToday())
  const [dueDate, setDueDate] = useState('')
  const [discount, setDiscount] = useState('0')
  const [taxPercent, setTaxPercent] = useState('0')
  const [notes, setNotes] = useState('')
  const [deductStock, setDeductStock] = useState(true)
  const [lines, setLines] = useState<LineDraft[]>([])

  const { items, loading, error, reload } = useApiList<InvoiceSummary>('/invoices',
    { ...(query.trim() ? { q: query.trim() } : {}), ...(statusFilter ? { status: statusFilter } : {}) })
  const { items: customers } = useApiList<Customer>('/customers')
  const { items: vehicles } = useApiList<Vehicle>('/vehicles',
    customerId ? { customerId } : undefined, Boolean(customerId))
  const { items: services } = useApiList<ServiceCatalogItem>('/services')
  const { items: products } = useApiList<Product>('/inventory/products')
  const { items: jobs } = useApiList<JobCardSummary>('/job-cards')
  const { settings } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()
  const location = useLocation()

  const openCreate = (prefill?: PrefillState) => {
    setCustomerId(prefill?.prefillCustomerId ?? null)
    setVehicleId(prefill?.prefillVehicleId ?? null)
    setJobCardId(prefill?.prefillJobCardId ?? null)
    setInvoiceDate(isoToday())
    setDueDate('')
    setDiscount('0')
    setTaxPercent(settings?.taxEnabled ? String(settings.defaultTaxPercent) : '0')
    setNotes('')
    setDeductStock(true)
    setLines([])
    setFormError('')
    setDialogOpen(true)
  }

  // Arriving here from "Raise invoice" on a job card pre-fills the form.
  useEffect(() => {
    const state = location.state as PrefillState | null
    if (state?.prefillJobCardId) {
      openCreate(state)
      navigate(location.pathname, { replace: true, state: null })
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [location.state])

  const save = async () => {
    setFormError('')
    setBusy(true)
    try {
      const { data } = await api.post('/invoices', {
        customerId, vehicleId, jobCardId,
        invoiceDate, dueDate: dueDate || null,
        discountAmount: Number(discount || 0),
        taxPercent: Number(taxPercent || 0),
        notes: notes || null,
        deductStock,
        items: lines.map((l) => ({
          itemType: l.itemType,
          productId: l.productId,
          serviceId: l.serviceId,
          description: l.description,
          quantity: Number(l.quantity || 1),
          unitPrice: l.unitPrice === '' ? null : Number(l.unitPrice),
        })),
      })
      toast.success(`Invoice ${data.invoiceNumber} raised.`)
      setDialogOpen(false)
      navigate(`/invoices/${data.id}`)
    } catch (e) {
      setFormError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const totals = items.reduce(
    (acc, i) => {
      if (i.invoice.status === 'CANCELLED') return acc
      return {
        billed: acc.billed + Number(i.invoice.total),
        paid: acc.paid + Number(i.invoice.amountPaid),
        due: acc.due + Number(i.invoice.balanceDue),
      }
    },
    { billed: 0, paid: 0, due: 0 },
  )

  const columns: Column<InvoiceSummary>[] = [
    { key: 'number', label: 'Invoice', value: (i) => i.invoice.invoiceNumber,
      render: (i) => (
        <Typography variant="body2" fontWeight={700}>{i.invoice.invoiceNumber}</Typography>
      ) },
    { key: 'date', label: 'Date', value: (i) => i.invoice.invoiceDate,
      render: (i) => formatDate(i.invoice.invoiceDate) },
    { key: 'customer', label: 'Customer', value: (i) => i.customerName,
      render: (i) => i.customerName },
    { key: 'vehicle', label: 'Vehicle', value: (i) => i.registrationNo, hideBelow: 'md',
      render: (i) => i.registrationNo || '-' },
    { key: 'job', label: 'Job', value: (i) => i.jobNumber, hideBelow: 'lg',
      render: (i) => i.jobNumber || '-' },
    { key: 'status', label: 'Status', value: (i) => i.invoice.status,
      render: (i) => <StatusChip status={i.invoice.status} /> },
    { key: 'total', label: 'Total', align: 'right', value: (i) => Number(i.invoice.total),
      render: (i) => money(i.invoice.total) },
    { key: 'balance', label: 'Balance', align: 'right',
      value: (i) => Number(i.invoice.balanceDue),
      render: (i) => (
        <Typography
          variant="body2" fontWeight={700}
          color={Number(i.invoice.balanceDue) > 0 ? 'error.main' : 'success.main'}
        >
          {money(i.invoice.balanceDue)}
        </Typography>
      ) },
    { key: 'actions', label: '', align: 'right', sortable: false, width: 56,
      render: (i) => (
        <Tooltip title="Print invoice">
          <IconButton
            size="small"
            onClick={(e) => {
              e.stopPropagation()
              openDocument(`/invoices/${i.invoice.id}/pdf`)
                .catch((err) => toast.error(errorMessage(err)))
            }}
          >
            <PrintIcon fontSize="small" />
          </IconButton>
        </Tooltip>
      ) },
  ]

  if (error) return <ErrorState message={error} onRetry={reload} />

  const uninvoicedJobs = jobs.filter((j) => !j.invoiced)

  return (
    <Box>
      <PageHeader
        title="Invoices"
        subtitle={`${items.length} invoice${items.length === 1 ? '' : 's'}`}
        actions={
          <>
            <TextField
              select size="small" value={statusFilter} sx={{ width: 170 }}
              onChange={(e) => setStatusFilter(e.target.value as InvoiceStatus | '')}
            >
              <MenuItem value="">All invoices</MenuItem>
              {STATUSES.map((s) => (
                <MenuItem key={s} value={s}>
                  {s.replace('_', ' ').charAt(0) + s.replace('_', ' ').slice(1).toLowerCase()}
                </MenuItem>
              ))}
            </TextField>
            <SearchField value={query} onChange={setQuery} placeholder="Invoice number"
                         width={200} />
            <Button variant="contained" startIcon={<AddIcon />} onClick={() => openCreate()}>
              New invoice
            </Button>
          </>
        }
      />

      <Grid container spacing={2} sx={{ mb: 3 }}>
        <Grid size={{ xs: 12, sm: 4 }}>
          <StatCard label="Billed (listed)" value={money(totals.billed)} tone="accent" />
        </Grid>
        <Grid size={{ xs: 12, sm: 4 }}>
          <StatCard label="Received" value={money(totals.paid)} tone="success" />
        </Grid>
        <Grid size={{ xs: 12, sm: 4 }}>
          <StatCard
            label="Still owed" value={money(totals.due)}
            tone={totals.due > 0 ? 'error' : 'default'}
          />
        </Grid>
      </Grid>

      <DataTable
        columns={columns} rows={items} loading={loading}
        getRowKey={(i) => i.invoice.id}
        onRowClick={(i) => navigate(`/invoices/${i.invoice.id}`)}
        initialSort={{ key: 'number', direction: 'desc' }}
        emptyTitle={query || statusFilter ? 'No invoices matched' : 'No invoices yet'}
        emptyDescription="Raise an invoice from a finished job card, from an approved quotation, or from scratch."
        emptyAction={!query && !statusFilter
          ? <Button variant="contained" onClick={() => openCreate()}>Raise an invoice</Button>
          : undefined}
      />

      <FormDialog
        open={dialogOpen}
        title="New invoice"
        onClose={() => setDialogOpen(false)}
        onSubmit={save}
        busy={busy}
        maxWidth="md"
        submitLabel="Raise invoice"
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
            getOptionLabel={(v) => `${v.registrationNo}`}
            value={vehicles.find((v) => v.id === vehicleId) ?? null}
            onChange={(_, value) => setVehicleId(value?.id ?? null)}
            renderInput={(params) => <TextField {...params} label="Vehicle (optional)" />}
          />
        </Stack>

        <Autocomplete
          options={uninvoicedJobs}
          getOptionLabel={(j) =>
            `${j.jobCard.jobNumber}  -  ${j.registrationNo}  -  ${j.customerName}`}
          value={uninvoicedJobs.find((j) => j.jobCard.id === jobCardId) ?? null}
          onChange={(_, value) => {
            setJobCardId(value?.jobCard.id ?? null)
            if (value) {
              setCustomerId(value.jobCard.customerId)
              setVehicleId(value.jobCard.vehicleId)
            }
          }}
          renderInput={(params) => (
            <TextField
              {...params} label="Against job card (optional)"
              helperText="Linking the job card keeps the profitability report accurate."
            />
          )}
        />

        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Invoice date" type="date" value={invoiceDate} fullWidth
            onChange={(e) => setInvoiceDate(e.target.value)}
            slotProps={{ inputLabel: { shrink: true } }}
          />
          <TextField
            label="Due date (optional)" type="date" value={dueDate} fullWidth
            onChange={(e) => setDueDate(e.target.value)}
            slotProps={{ inputLabel: { shrink: true } }}
          />
        </Stack>

        <LineItemEditor
          lines={lines} onChange={setLines} services={services} products={products}
        />

        <FormControlLabel
          control={
            <Switch checked={deductStock} onChange={(e) => setDeductStock(e.target.checked)} />
          }
          label={
            <Stack>
              <Typography variant="body2">Take the parts out of stock now</Typography>
              <Typography variant="caption" color="text.secondary">
                Turn this off if the parts were already issued to the job card on the floor.
              </Typography>
            </Stack>
          }
        />

        <TotalsPanel
          subtotal={linesSubtotal(lines)}
          discount={discount} onDiscountChange={setDiscount}
          taxPercent={taxPercent} onTaxChange={setTaxPercent}
          taxLabel={settings?.taxLabel ?? 'GST'}
        />

        <TextField
          label="Notes and terms" value={notes} fullWidth multiline minRows={2}
          onChange={(e) => setNotes(e.target.value)}
          helperText="Leave blank to use the default invoice terms from Settings."
        />
      </FormDialog>
    </Box>
  )
}
'''

FILES["src/pages/InvoiceDetailPage.tsx"] = '''import {
  Alert, Box, Button, Chip, Grid, LinearProgress, MenuItem, Stack, Table, TableBody,
  TableCell, TableHead, TableRow, TextField, Typography,
} from '@mui/material'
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
'''

FILES["src/pages/PaymentsPage.tsx"] = '''import {
  Alert, Autocomplete, Box, Button, Chip, Grid, IconButton, MenuItem, Stack, TextField,
  Tooltip, Typography,
} from '@mui/material'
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
'''


def main():
    for name, body in FILES.items():
        target = ROOT / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
    print("wrote %d files" % len(FILES))


if __name__ == "__main__":
    main()
