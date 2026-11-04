import {
  Alert, Autocomplete, Box, Button, FormControlLabel, IconButton, MenuItem, Stack, Switch, TextField, Tooltip, Typography,
} from '@mui/material'
import Grid from '@mui/material/Grid2'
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
