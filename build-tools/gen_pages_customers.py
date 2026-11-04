"""Generates the data-loading hook plus the customer, vehicle and service catalogue pages."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent / "frontend"

FILES = {}

FILES["src/hooks/useApiData.ts"] = '''import { useCallback, useEffect, useState } from 'react'
import { api, errorMessage } from '../api/client'

/**
 * Loads a GET endpoint and keeps loading/error state with it. Every list screen
 * uses this, so refresh-after-save is one call rather than bespoke plumbing.
 */
export function useApiData<T>(path: string, params?: Record<string, unknown>, enabled = true) {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(enabled)
  const [error, setError] = useState('')

  const serialisedParams = JSON.stringify(params ?? {})

  const reload = useCallback(async () => {
    if (!enabled) {
      setLoading(false)
      return
    }
    setError('')
    try {
      const { data: body } = await api.get<T>(path, { params: JSON.parse(serialisedParams) })
      setData(body)
    } catch (e) {
      setError(errorMessage(e))
    } finally {
      setLoading(false)
    }
  }, [path, serialisedParams, enabled])

  useEffect(() => {
    let cancelled = false
    const run = async () => {
      setLoading(true)
      await reload()
      if (cancelled) return
    }
    run()
    return () => { cancelled = true }
  }, [reload])

  return { data, loading, error, reload, setData }
}

/** Convenience wrapper for endpoints that return an array. */
export function useApiList<T>(path: string, params?: Record<string, unknown>, enabled = true) {
  const result = useApiData<T[]>(path, params, enabled)
  return { ...result, items: result.data ?? [] }
}
'''

FILES["src/pages/CustomersPage.tsx"] = '''import {
  Box, Button, IconButton, MenuItem, Stack, TextField, Tooltip, Typography,
} from '@mui/material'
import AddIcon from '@mui/icons-material/Add'
import EditIcon from '@mui/icons-material/EditOutlined'
import DeleteIcon from '@mui/icons-material/DeleteOutline'
import PersonIcon from '@mui/icons-material/PersonOutline'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, errorMessage } from '../api/client'
import type { Customer } from '../api/types'
import { useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { DataTable, type Column } from '../components/DataTable'
import { SearchField } from '../components/SearchField'
import { FormDialog } from '../components/FormDialog'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { useAuth } from '../auth/AuthContext'
import { formatDate } from '../util/format'

const BLANK = {
  name: '', phone: '', altPhone: '', email: '',
  address: '', city: '', enquirySource: '', notes: '',
}

export function CustomersPage() {
  const [query, setQuery] = useState('')
  const [dialogOpen, setDialogOpen] = useState(false)
  const [editing, setEditing] = useState<Customer | null>(null)
  const [form, setForm] = useState({ ...BLANK })
  const [formError, setFormError] = useState('')
  const [busy, setBusy] = useState(false)
  const [deleting, setDeleting] = useState<Customer | null>(null)

  const { items, loading, error, reload } = useApiList<Customer>('/customers',
    query.trim() ? { q: query.trim() } : undefined)
  const { items: sources } = useApiList<string>('/customers/enquiry-sources')
  const toast = useToast()
  const navigate = useNavigate()
  const { can } = useAuth()

  const openCreate = () => {
    setEditing(null)
    setForm({ ...BLANK })
    setFormError('')
    setDialogOpen(true)
  }

  const openEdit = (c: Customer) => {
    setEditing(c)
    setForm({
      name: c.name, phone: c.phone, altPhone: c.altPhone ?? '', email: c.email ?? '',
      address: c.address ?? '', city: c.city ?? '',
      enquirySource: c.enquirySource ?? '', notes: c.notes ?? '',
    })
    setFormError('')
    setDialogOpen(true)
  }

  const save = async () => {
    setFormError('')
    setBusy(true)
    try {
      if (editing) {
        await api.put(`/customers/${editing.id}`, form)
        toast.success(`${form.name} updated.`)
      } else {
        await api.post('/customers', form)
        toast.success(`${form.name} added.`)
      }
      setDialogOpen(false)
      reload()
    } catch (e) {
      setFormError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const remove = async () => {
    if (!deleting) return
    setBusy(true)
    try {
      await api.delete(`/customers/${deleting.id}`)
      toast.success(`${deleting.name} removed.`)
      setDeleting(null)
      reload()
    } catch (e) {
      toast.error(errorMessage(e))
      setDeleting(null)
    } finally {
      setBusy(false)
    }
  }

  const columns: Column<Customer>[] = [
    {
      key: 'name', label: 'Customer', value: (c) => c.name,
      render: (c) => (
        <Stack>
          <Typography variant="body2" fontWeight={600}>{c.name}</Typography>
          {c.city && (
            <Typography variant="caption" color="text.secondary">{c.city}</Typography>
          )}
        </Stack>
      ),
    },
    { key: 'phone', label: 'Phone', value: (c) => c.phone, render: (c) => c.phone },
    {
      key: 'email', label: 'Email', hideBelow: 'md',
      value: (c) => c.email ?? '', render: (c) => c.email ?? '-',
    },
    {
      key: 'source', label: 'Source', hideBelow: 'md',
      value: (c) => c.enquirySource ?? '', render: (c) => c.enquirySource ?? '-',
    },
    {
      key: 'created', label: 'Added', hideBelow: 'lg',
      value: (c) => c.createdAt ?? '', render: (c) => formatDate(c.createdAt),
    },
    {
      key: 'actions', label: '', align: 'right', sortable: false, width: 110,
      render: (c) => (
        <Stack direction="row" spacing={0.5} justifyContent="flex-end">
          <Tooltip title="Open record">
            <IconButton size="small"
                        onClick={(e) => { e.stopPropagation(); navigate(`/customers/${c.id}`) }}>
              <PersonIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          {can('manageCustomers') && (
            <Tooltip title="Edit">
              <IconButton size="small" onClick={(e) => { e.stopPropagation(); openEdit(c) }}>
                <EditIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          )}
          {can('deleteFinancialRecords') && (
            <Tooltip title="Delete">
              <IconButton size="small" color="error"
                          onClick={(e) => { e.stopPropagation(); setDeleting(c) }}>
                <DeleteIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          )}
        </Stack>
      ),
    },
  ]

  if (error) return <ErrorState message={error} onRetry={reload} />

  return (
    <Box>
      <PageHeader
        title="Customers"
        subtitle={`${items.length} customer${items.length === 1 ? '' : 's'} on file`}
        actions={
          <>
            <SearchField value={query} onChange={setQuery}
                         placeholder="Name, phone or email" />
            {can('manageCustomers') && (
              <Button variant="contained" startIcon={<AddIcon />} onClick={openCreate}>
                New customer
              </Button>
            )}
          </>
        }
      />

      <DataTable
        columns={columns}
        rows={items}
        loading={loading}
        getRowKey={(c) => c.id}
        onRowClick={(c) => navigate(`/customers/${c.id}`)}
        initialSort={{ key: 'name', direction: 'asc' }}
        emptyTitle={query ? 'No customers matched' : 'No customers yet'}
        emptyDescription={query
          ? 'Try a shorter search, or part of the phone number.'
          : 'Add your first customer, then register their vehicle.'}
        emptyAction={can('manageCustomers') && !query
          ? <Button variant="contained" onClick={openCreate}>Add a customer</Button>
          : undefined}
      />

      <FormDialog
        open={dialogOpen}
        title={editing ? `Edit ${editing.name}` : 'New customer'}
        onClose={() => setDialogOpen(false)}
        onSubmit={save}
        busy={busy}
        submitDisabled={!form.name.trim() || form.phone.replace(/\\D/g, '').length < 7}
      >
        {formError && <Typography color="error" variant="body2">{formError}</Typography>}
        <TextField
          label="Full name" value={form.name} required autoFocus fullWidth
          onChange={(e) => setForm({ ...form, name: e.target.value })}
        />
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Phone" value={form.phone} required fullWidth
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
          />
          <TextField
            label="Alternate phone" value={form.altPhone} fullWidth
            onChange={(e) => setForm({ ...form, altPhone: e.target.value })}
          />
        </Stack>
        <TextField
          label="Email" value={form.email} fullWidth type="email"
          onChange={(e) => setForm({ ...form, email: e.target.value })}
        />
        <TextField
          label="Address" value={form.address} fullWidth multiline minRows={2}
          onChange={(e) => setForm({ ...form, address: e.target.value })}
        />
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Town or city" value={form.city} fullWidth
            onChange={(e) => setForm({ ...form, city: e.target.value })}
          />
          <TextField
            label="How did they find us" value={form.enquirySource} fullWidth select
            onChange={(e) => setForm({ ...form, enquirySource: e.target.value })}
          >
            <MenuItem value="">Not recorded</MenuItem>
            {sources.map((s) => <MenuItem key={s} value={s}>{s}</MenuItem>)}
          </TextField>
        </Stack>
        <TextField
          label="Notes" value={form.notes} fullWidth multiline minRows={2}
          onChange={(e) => setForm({ ...form, notes: e.target.value })}
          helperText="Preferences, past complaints, anything worth remembering."
        />
      </FormDialog>

      <ConfirmDialog
        open={Boolean(deleting)}
        title="Delete this customer?"
        message={deleting
          ? `${deleting.name} will be removed along with their vehicles. This cannot be undone, and it is only possible because they have no job cards, invoices or payments.`
          : ''}
        confirmLabel="Delete"
        destructive
        busy={busy}
        onCancel={() => setDeleting(null)}
        onConfirm={remove}
      />
    </Box>
  )
}
'''

FILES["src/pages/CustomerDetailPage.tsx"] = '''import {
  Box, Button, Chip, Divider, Grid, LinearProgress, Stack, Tab, Tabs, Typography,
} from '@mui/material'
import ArrowBackIcon from '@mui/icons-material/ArrowBack'
import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import type { Invoice, JobCard, Payment, Vehicle } from '../api/types'
import { useApiData } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { SectionCard } from '../components/SectionCard'
import { LabelValue } from '../components/LabelValue'
import { StatCard } from '../components/StatCard'
import { StatusChip } from '../components/StatusChip'
import { DataTable, type Column } from '../components/DataTable'
import { ErrorState } from '../components/EmptyState'
import { formatDate, money, prettyEnum } from '../util/format'

interface CustomerHistory {
  customer: {
    id: number; name: string; phone: string; altPhone?: string; email?: string
    address?: string; city?: string; enquirySource?: string; notes?: string; createdAt?: string
  }
  vehicles: Vehicle[]
  jobCards: JobCard[]
  invoices: Invoice[]
  payments: Payment[]
  lifetimeBilled: number
  lifetimePaid: number
  outstanding: number
}

export function CustomerDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [tab, setTab] = useState(0)
  const { data, loading, error, reload } =
    useApiData<CustomerHistory>(`/customers/${id}/history`)

  if (loading) return <LinearProgress />
  if (error) return <ErrorState message={error} onRetry={reload} />
  if (!data) return null

  const c = data.customer

  const vehicleColumns: Column<Vehicle>[] = [
    { key: 'reg', label: 'Registration', render: (v) => (
      <Typography variant="body2" fontWeight={700}>{v.registrationNo}</Typography>
    ) },
    { key: 'vehicle', label: 'Vehicle',
      render: (v) => [v.brand, v.model].filter(Boolean).join(' ') || '-' },
    { key: 'color', label: 'Colour', render: (v) => v.color ?? '-' },
    { key: 'year', label: 'Year', render: (v) => v.yearOfManufacture ?? '-' },
  ]

  const jobColumns: Column<JobCard>[] = [
    { key: 'job', label: 'Job', render: (j) => (
      <Typography variant="body2" fontWeight={700}>{j.jobNumber}</Typography>
    ) },
    { key: 'description', label: 'Work', render: (j) => (
      <Typography variant="body2" noWrap sx={{ maxWidth: 320 }}>
        {j.description ?? '-'}
      </Typography>
    ) },
    { key: 'status', label: 'Status', render: (j) => <StatusChip status={j.status} /> },
    { key: 'promised', label: 'Promised', render: (j) => formatDate(j.promisedDate) },
    { key: 'estimate', label: 'Estimate', align: 'right',
      value: (j) => Number(j.estimatedPrice), render: (j) => money(j.estimatedPrice) },
  ]

  const invoiceColumns: Column<Invoice>[] = [
    { key: 'number', label: 'Invoice', render: (i) => (
      <Typography variant="body2" fontWeight={700}>{i.invoiceNumber}</Typography>
    ) },
    { key: 'date', label: 'Date', render: (i) => formatDate(i.invoiceDate) },
    { key: 'status', label: 'Status', render: (i) => <StatusChip status={i.status} /> },
    { key: 'total', label: 'Total', align: 'right',
      value: (i) => Number(i.total), render: (i) => money(i.total) },
    { key: 'paid', label: 'Paid', align: 'right',
      value: (i) => Number(i.amountPaid), render: (i) => money(i.amountPaid) },
    { key: 'balance', label: 'Balance', align: 'right',
      value: (i) => Number(i.balanceDue),
      render: (i) => (
        <Typography variant="body2"
                    color={Number(i.balanceDue) > 0 ? 'error.main' : 'text.secondary'}>
          {money(i.balanceDue)}
        </Typography>
      ) },
  ]

  const paymentColumns: Column<Payment>[] = [
    { key: 'receipt', label: 'Receipt', render: (p) => p.receiptNumber },
    { key: 'date', label: 'Date', render: (p) => formatDate(p.paymentDate) },
    { key: 'mode', label: 'Mode', render: (p) => prettyEnum(p.paymentMode) },
    { key: 'ref', label: 'Reference', render: (p) => p.referenceNo ?? '-' },
    { key: 'type', label: 'Type',
      render: (p) => p.advance ? <Chip label="Advance" size="small" color="info" /> : 'Against invoice' },
    { key: 'amount', label: 'Amount', align: 'right',
      value: (p) => Number(p.amount), render: (p) => money(p.amount) },
  ]

  return (
    <Box>
      <PageHeader
        title={c.name}
        subtitle={[c.phone, c.city].filter(Boolean).join('  -  ')}
        crumbs={[{ label: 'Customers', to: '/customers' }, { label: c.name }]}
        actions={
          <Button startIcon={<ArrowBackIcon />} onClick={() => navigate('/customers')}
                  variant="outlined" size="small">
            Back
          </Button>
        }
      />

      <Grid container spacing={2} sx={{ mb: 3 }}>
        <Grid size={{ xs: 12, sm: 6, lg: 3 }}>
          <StatCard label="Lifetime billed" value={money(data.lifetimeBilled)} tone="accent" />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, lg: 3 }}>
          <StatCard label="Lifetime paid" value={money(data.lifetimePaid)} tone="success" />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, lg: 3 }}>
          <StatCard
            label="Outstanding" value={money(data.outstanding)}
            tone={Number(data.outstanding) > 0 ? 'error' : 'default'}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, lg: 3 }}>
          <StatCard
            label="Visits" value={data.jobCards.length}
            hint={`${data.vehicles.length} vehicle(s) registered`}
          />
        </Grid>
      </Grid>

      <Grid container spacing={2}>
        <Grid size={{ xs: 12, lg: 4 }}>
          <SectionCard title="Contact details">
            <Stack spacing={2}>
              <LabelValue label="Phone" value={c.phone} />
              {c.altPhone && <LabelValue label="Alternate phone" value={c.altPhone} />}
              <LabelValue label="Email" value={c.email || '-'} />
              <LabelValue label="Address" value={c.address || '-'} />
              <LabelValue label="Town or city" value={c.city || '-'} />
              <LabelValue label="Enquiry source" value={c.enquirySource || '-'} />
              <LabelValue label="Customer since" value={formatDate(c.createdAt)} />
              <Divider />
              <LabelValue label="Follow-up notes" value={c.notes || 'None recorded'} />
            </Stack>
          </SectionCard>
        </Grid>

        <Grid size={{ xs: 12, lg: 8 }}>
          <Box sx={{ mb: 2 }}>
            <Tabs value={tab} onChange={(_, v) => setTab(v)}>
              <Tab label={`Vehicles (${data.vehicles.length})`} />
              <Tab label={`Job cards (${data.jobCards.length})`} />
              <Tab label={`Invoices (${data.invoices.length})`} />
              <Tab label={`Payments (${data.payments.length})`} />
            </Tabs>
          </Box>

          {tab === 0 && (
            <DataTable
              columns={vehicleColumns} rows={data.vehicles}
              getRowKey={(v) => v.id}
              onRowClick={(v) => navigate(`/vehicles/${v.id}`)}
              emptyTitle="No vehicles registered"
              emptyDescription="Register a vehicle before opening a job card."
            />
          )}
          {tab === 1 && (
            <DataTable
              columns={jobColumns} rows={data.jobCards}
              getRowKey={(j) => j.id}
              onRowClick={(j) => navigate(`/job-cards/${j.id}`)}
              emptyTitle="No job cards yet"
            />
          )}
          {tab === 2 && (
            <DataTable
              columns={invoiceColumns} rows={data.invoices}
              getRowKey={(i) => i.id}
              onRowClick={(i) => navigate(`/invoices/${i.id}`)}
              emptyTitle="No invoices raised"
            />
          )}
          {tab === 3 && (
            <DataTable
              columns={paymentColumns} rows={data.payments}
              getRowKey={(p) => p.id}
              emptyTitle="No payments recorded"
            />
          )}
        </Grid>
      </Grid>
    </Box>
  )
}
'''

FILES["src/pages/VehiclesPage.tsx"] = '''import {
  Autocomplete, Box, Button, IconButton, MenuItem, Stack, TextField, Tooltip, Typography,
} from '@mui/material'
import AddIcon from '@mui/icons-material/Add'
import EditIcon from '@mui/icons-material/EditOutlined'
import DeleteIcon from '@mui/icons-material/DeleteOutline'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, errorMessage } from '../api/client'
import type { Customer, Vehicle } from '../api/types'
import { useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { DataTable, type Column } from '../components/DataTable'
import { SearchField } from '../components/SearchField'
import { FormDialog } from '../components/FormDialog'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { useAuth } from '../auth/AuthContext'

const BLANK = {
  customerId: null as number | null, registrationNo: '', brand: '', model: '',
  color: '', yearOfManufacture: '', vin: '', notes: '',
}

export function VehiclesPage() {
  const [query, setQuery] = useState('')
  const [dialogOpen, setDialogOpen] = useState(false)
  const [editing, setEditing] = useState<Vehicle | null>(null)
  const [form, setForm] = useState({ ...BLANK })
  const [formError, setFormError] = useState('')
  const [busy, setBusy] = useState(false)
  const [deleting, setDeleting] = useState<Vehicle | null>(null)

  const { items, loading, error, reload } = useApiList<Vehicle>('/vehicles',
    query.trim() ? { q: query.trim() } : undefined)
  const { items: customers } = useApiList<Customer>('/customers')
  const { items: brands } = useApiList<string>('/vehicles/brands')
  const toast = useToast()
  const navigate = useNavigate()
  const { can } = useAuth()

  const customerName = (id: number) =>
    customers.find((c) => c.id === id)?.name ?? '-'

  const openCreate = () => {
    setEditing(null)
    setForm({ ...BLANK })
    setFormError('')
    setDialogOpen(true)
  }

  const openEdit = (v: Vehicle) => {
    setEditing(v)
    setForm({
      customerId: v.customerId, registrationNo: v.registrationNo,
      brand: v.brand ?? '', model: v.model ?? '', color: v.color ?? '',
      yearOfManufacture: v.yearOfManufacture ? String(v.yearOfManufacture) : '',
      vin: v.vin ?? '', notes: v.notes ?? '',
    })
    setFormError('')
    setDialogOpen(true)
  }

  const save = async () => {
    setFormError('')
    setBusy(true)
    const payload = {
      ...form,
      yearOfManufacture: form.yearOfManufacture ? Number(form.yearOfManufacture) : null,
    }
    try {
      if (editing) {
        await api.put(`/vehicles/${editing.id}`, payload)
        toast.success(`${form.registrationNo} updated.`)
      } else {
        await api.post('/vehicles', payload)
        toast.success(`${form.registrationNo} registered.`)
      }
      setDialogOpen(false)
      reload()
    } catch (e) {
      setFormError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const remove = async () => {
    if (!deleting) return
    setBusy(true)
    try {
      await api.delete(`/vehicles/${deleting.id}`)
      toast.success(`${deleting.registrationNo} removed.`)
      setDeleting(null)
      reload()
    } catch (e) {
      toast.error(errorMessage(e))
      setDeleting(null)
    } finally {
      setBusy(false)
    }
  }

  const columns: Column<Vehicle>[] = [
    { key: 'reg', label: 'Registration', value: (v) => v.registrationNo,
      render: (v) => (
        <Typography variant="body2" fontWeight={700}
                    sx={{ fontFamily: 'Consolas, monospace' }}>
          {v.registrationNo}
        </Typography>
      ) },
    { key: 'vehicle', label: 'Vehicle',
      value: (v) => [v.brand, v.model].filter(Boolean).join(' '),
      render: (v) => [v.brand, v.model].filter(Boolean).join(' ') || '-' },
    { key: 'color', label: 'Colour', value: (v) => v.color ?? '',
      render: (v) => v.color ?? '-', hideBelow: 'sm' },
    { key: 'year', label: 'Year', value: (v) => v.yearOfManufacture ?? 0,
      render: (v) => v.yearOfManufacture ?? '-', hideBelow: 'md' },
    { key: 'owner', label: 'Owner', value: (v) => customerName(v.customerId),
      render: (v) => customerName(v.customerId) },
    { key: 'actions', label: '', align: 'right', sortable: false, width: 90,
      render: (v) => (
        <Stack direction="row" spacing={0.5} justifyContent="flex-end">
          {can('manageCustomers') && (
            <Tooltip title="Edit">
              <IconButton size="small" onClick={(e) => { e.stopPropagation(); openEdit(v) }}>
                <EditIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          )}
          {can('deleteFinancialRecords') && (
            <Tooltip title="Delete">
              <IconButton size="small" color="error"
                          onClick={(e) => { e.stopPropagation(); setDeleting(v) }}>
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
        title="Vehicles"
        subtitle={`${items.length} vehicle${items.length === 1 ? '' : 's'} registered`}
        actions={
          <>
            <SearchField value={query} onChange={setQuery}
                         placeholder="Registration, brand or model" />
            {can('manageCustomers') && (
              <Button variant="contained" startIcon={<AddIcon />} onClick={openCreate}>
                Register vehicle
              </Button>
            )}
          </>
        }
      />

      <DataTable
        columns={columns} rows={items} loading={loading}
        getRowKey={(v) => v.id}
        onRowClick={(v) => navigate(`/vehicles/${v.id}`)}
        emptyTitle={query ? 'No vehicles matched' : 'No vehicles yet'}
        emptyDescription={query
          ? 'Registration numbers are stored without spaces, so KL14AB1234 also finds KL 14 AB 1234.'
          : 'Register a vehicle against a customer to start a job card.'}
        emptyAction={can('manageCustomers') && !query
          ? <Button variant="contained" onClick={openCreate}>Register a vehicle</Button>
          : undefined}
      />

      <FormDialog
        open={dialogOpen}
        title={editing ? `Edit ${editing.registrationNo}` : 'Register a vehicle'}
        onClose={() => setDialogOpen(false)}
        onSubmit={save}
        busy={busy}
        submitDisabled={!form.customerId || form.registrationNo.trim().length < 4}
      >
        {formError && <Typography color="error" variant="body2">{formError}</Typography>}
        <Autocomplete
          options={customers}
          getOptionLabel={(c) => `${c.name}  -  ${c.phone}`}
          value={customers.find((c) => c.id === form.customerId) ?? null}
          onChange={(_, value) => setForm({ ...form, customerId: value?.id ?? null })}
          renderInput={(params) => (
            <TextField {...params} label="Owner" required autoFocus
                       helperText="Search by name or phone number." />
          )}
          disabled={Boolean(editing)}
        />
        <TextField
          label="Registration number" value={form.registrationNo} required fullWidth
          onChange={(e) => setForm({ ...form, registrationNo: e.target.value.toUpperCase() })}
          helperText="Spaces and hyphens are ignored: KL 14 AB 1234 is stored as KL14AB1234."
        />
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Brand" value={form.brand} fullWidth select
            onChange={(e) => setForm({ ...form, brand: e.target.value })}
          >
            <MenuItem value="">Not recorded</MenuItem>
            {brands.map((b) => <MenuItem key={b} value={b}>{b}</MenuItem>)}
          </TextField>
          <TextField
            label="Model" value={form.model} fullWidth
            onChange={(e) => setForm({ ...form, model: e.target.value })}
          />
        </Stack>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Colour" value={form.color} fullWidth
            onChange={(e) => setForm({ ...form, color: e.target.value })}
          />
          <TextField
            label="Year" value={form.yearOfManufacture} fullWidth type="number"
            onChange={(e) => setForm({ ...form, yearOfManufacture: e.target.value })}
          />
        </Stack>
        <TextField
          label="Chassis / VIN" value={form.vin} fullWidth
          onChange={(e) => setForm({ ...form, vin: e.target.value })}
        />
        <TextField
          label="Notes" value={form.notes} fullWidth multiline minRows={2}
          onChange={(e) => setForm({ ...form, notes: e.target.value })}
          helperText="Existing damage, previous modifications, paint details."
        />
      </FormDialog>

      <ConfirmDialog
        open={Boolean(deleting)}
        title="Delete this vehicle?"
        message={deleting
          ? `${deleting.registrationNo} will be removed. Only possible while it has no job cards against it.`
          : ''}
        confirmLabel="Delete" destructive busy={busy}
        onCancel={() => setDeleting(null)}
        onConfirm={remove}
      />
    </Box>
  )
}
'''

FILES["src/pages/VehicleDetailPage.tsx"] = '''import {
  Box, Button, Card, CardMedia, Chip, Grid, LinearProgress, Stack, Typography,
} from '@mui/material'
import ArrowBackIcon from '@mui/icons-material/ArrowBack'
import { useNavigate, useParams } from 'react-router-dom'
import type { JobPhoto, Vehicle } from '../api/types'
import { useApiData } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { SectionCard } from '../components/SectionCard'
import { LabelValue } from '../components/LabelValue'
import { StatusChip } from '../components/StatusChip'
import { EmptyState, ErrorState } from '../components/EmptyState'
import { formatDate, formatDateTime } from '../util/format'

interface PastModification {
  jobCardId: number
  jobNumber: string
  status: string
  description?: string
  deliveredAt?: string
  beforePhotos: JobPhoto[]
  afterPhotos: JobPhoto[]
}

interface VehicleDetail {
  vehicle: Vehicle
  customerName: string
  customerPhone: string
  history: PastModification[]
}

function PhotoStrip({ title, photos }: { title: string; photos: JobPhoto[] }) {
  if (photos.length === 0) return null
  return (
    <Box>
      <Typography variant="overline" color="text.secondary">{title}</Typography>
      <Stack direction="row" spacing={1} sx={{ mt: 0.5, overflowX: 'auto', pb: 1 }}>
        {photos.map((p) => (
          <Card key={p.id} sx={{ width: 148, flexShrink: 0 }}>
            <CardMedia
              component="img"
              height={100}
              image={`/api/job-cards/photos/${p.id}/file`}
              alt={p.caption ?? p.originalName ?? 'photo'}
              sx={{ objectFit: 'cover', cursor: 'pointer' }}
              onClick={() => window.open(`/api/job-cards/photos/${p.id}/file`, '_blank')}
            />
            {p.caption && (
              <Typography variant="caption" sx={{ px: 1, py: 0.5, display: 'block' }} noWrap>
                {p.caption}
              </Typography>
            )}
          </Card>
        ))}
      </Stack>
    </Box>
  )
}

export function VehicleDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { data, loading, error, reload } = useApiData<VehicleDetail>(`/vehicles/${id}/detail`)

  if (loading) return <LinearProgress />
  if (error) return <ErrorState message={error} onRetry={reload} />
  if (!data) return null

  const v = data.vehicle

  return (
    <Box>
      <PageHeader
        title={v.registrationNo}
        subtitle={[v.brand, v.model, v.color].filter(Boolean).join(' ')}
        crumbs={[{ label: 'Vehicles', to: '/vehicles' }, { label: v.registrationNo }]}
        actions={
          <Button startIcon={<ArrowBackIcon />} variant="outlined" size="small"
                  onClick={() => navigate('/vehicles')}>
            Back
          </Button>
        }
      />

      <Grid container spacing={2}>
        <Grid size={{ xs: 12, lg: 4 }}>
          <SectionCard title="Vehicle">
            <Stack spacing={2}>
              <LabelValue label="Registration" value={v.registrationNo} mono />
              <LabelValue label="Brand" value={v.brand || '-'} />
              <LabelValue label="Model" value={v.model || '-'} />
              <LabelValue label="Colour" value={v.color || '-'} />
              <LabelValue label="Year" value={v.yearOfManufacture ?? '-'} />
              <LabelValue label="Chassis / VIN" value={v.vin || '-'} mono />
              <LabelValue label="Registered" value={formatDate(v.createdAt)} />
              <LabelValue label="Notes" value={v.notes || 'None recorded'} />
            </Stack>
          </SectionCard>

          <Box sx={{ mt: 2 }}>
            <SectionCard
              title="Owner"
              actions={
                <Button size="small" onClick={() => navigate(`/customers/${v.customerId}`)}>
                  Open
                </Button>
              }
            >
              <Stack spacing={2}>
                <LabelValue label="Name" value={data.customerName} />
                <LabelValue label="Phone" value={data.customerPhone} />
              </Stack>
            </SectionCard>
          </Box>
        </Grid>

        <Grid size={{ xs: 12, lg: 8 }}>
          <SectionCard
            title="Modification history"
            subtitle={`${data.history.length} job card(s) on this vehicle`}
          >
            {data.history.length === 0 ? (
              <EmptyState
                title="No work recorded yet"
                description="Job cards raised against this vehicle will appear here with their before and after photographs."
              />
            ) : (
              <Stack spacing={2.5} divider={<Box sx={{ borderTop: '1px solid rgba(255,255,255,0.07)' }} />}>
                {data.history.map((h) => (
                  <Box key={h.jobCardId}>
                    <Stack direction="row" spacing={1.5} alignItems="center" sx={{ mb: 1 }}>
                      <Typography
                        variant="body2" fontWeight={700}
                        sx={{ cursor: 'pointer', '&:hover': { color: 'primary.main' } }}
                        onClick={() => navigate(`/job-cards/${h.jobCardId}`)}
                      >
                        {h.jobNumber}
                      </Typography>
                      <StatusChip status={h.status} />
                      {h.deliveredAt && (
                        <Chip label={`Delivered ${formatDateTime(h.deliveredAt)}`} size="small"
                              variant="outlined" sx={{ height: 20, fontSize: '0.65rem' }} />
                      )}
                    </Stack>
                    {h.description && (
                      <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
                        {h.description}
                      </Typography>
                    )}
                    <Stack spacing={1.5}>
                      <PhotoStrip title="Before" photos={h.beforePhotos} />
                      <PhotoStrip title="After" photos={h.afterPhotos} />
                      {h.beforePhotos.length === 0 && h.afterPhotos.length === 0 && (
                        <Typography variant="caption" color="text.disabled">
                          No photographs were attached to this job.
                        </Typography>
                      )}
                    </Stack>
                  </Box>
                ))}
              </Stack>
            )}
          </SectionCard>
        </Grid>
      </Grid>
    </Box>
  )
}
'''

FILES["src/pages/ServicesPage.tsx"] = '''import {
  Box, Button, FormControlLabel, IconButton, MenuItem, Stack, Switch, TextField,
  Tooltip, Typography,
} from '@mui/material'
import AddIcon from '@mui/icons-material/Add'
import EditIcon from '@mui/icons-material/EditOutlined'
import DeleteIcon from '@mui/icons-material/DeleteOutline'
import { useMemo, useState } from 'react'
import { api, errorMessage } from '../api/client'
import type { ServiceCatalogItem } from '../api/types'
import { useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { DataTable, type Column } from '../components/DataTable'
import { SearchField } from '../components/SearchField'
import { FormDialog } from '../components/FormDialog'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { money } from '../util/format'

const UNITS = ['JOB', 'HOUR', 'PANEL', 'SQ.FT', 'METRE', 'SET', 'PIECE']

const BLANK = {
  name: '', category: '', description: '', defaultPrice: '', unit: 'JOB', active: true,
}

export function ServicesPage() {
  const [query, setQuery] = useState('')
  const [showInactive, setShowInactive] = useState(false)
  const [dialogOpen, setDialogOpen] = useState(false)
  const [editing, setEditing] = useState<ServiceCatalogItem | null>(null)
  const [form, setForm] = useState({ ...BLANK })
  const [formError, setFormError] = useState('')
  const [busy, setBusy] = useState(false)
  const [deleting, setDeleting] = useState<ServiceCatalogItem | null>(null)

  const { items, loading, error, reload } =
    useApiList<ServiceCatalogItem>('/services', { activeOnly: !showInactive })
  const { items: categories } = useApiList<string>('/services/categories')
  const toast = useToast()

  const filtered = useMemo(() => {
    const term = query.trim().toLowerCase()
    if (!term) return items
    return items.filter((s) =>
      s.name.toLowerCase().includes(term)
      || (s.category ?? '').toLowerCase().includes(term)
      || (s.description ?? '').toLowerCase().includes(term))
  }, [items, query])

  const openCreate = () => {
    setEditing(null)
    setForm({ ...BLANK })
    setFormError('')
    setDialogOpen(true)
  }

  const openEdit = (s: ServiceCatalogItem) => {
    setEditing(s)
    setForm({
      name: s.name, category: s.category ?? '', description: s.description ?? '',
      defaultPrice: String(s.defaultPrice), unit: s.unit, active: s.active,
    })
    setFormError('')
    setDialogOpen(true)
  }

  const save = async () => {
    setFormError('')
    setBusy(true)
    const payload = { ...form, defaultPrice: Number(form.defaultPrice || 0) }
    try {
      if (editing) {
        await api.put(`/services/${editing.id}`, payload)
        toast.success(`${form.name} updated.`)
      } else {
        await api.post('/services', payload)
        toast.success(`${form.name} added to the catalogue.`)
      }
      setDialogOpen(false)
      reload()
    } catch (e) {
      setFormError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const remove = async () => {
    if (!deleting) return
    setBusy(true)
    try {
      await api.delete(`/services/${deleting.id}`)
      toast.success(`${deleting.name} removed.`)
      setDeleting(null)
      reload()
    } catch (e) {
      toast.error(errorMessage(e))
      setDeleting(null)
    } finally {
      setBusy(false)
    }
  }

  const columns: Column<ServiceCatalogItem>[] = [
    { key: 'name', label: 'Service', value: (s) => s.name,
      render: (s) => (
        <Stack>
          <Typography variant="body2" fontWeight={600}>{s.name}</Typography>
          {s.description && (
            <Typography variant="caption" color="text.secondary" noWrap sx={{ maxWidth: 380 }}>
              {s.description}
            </Typography>
          )}
        </Stack>
      ) },
    { key: 'category', label: 'Category', value: (s) => s.category ?? '',
      render: (s) => s.category ?? '-' },
    { key: 'unit', label: 'Charged per', value: (s) => s.unit,
      render: (s) => s.unit, hideBelow: 'md' },
    { key: 'price', label: 'Default price', align: 'right',
      value: (s) => Number(s.defaultPrice),
      render: (s) => (
        <Typography variant="body2" fontWeight={600}>{money(s.defaultPrice)}</Typography>
      ) },
    { key: 'active', label: 'Status', value: (s) => (s.active ? 1 : 0),
      render: (s) => s.active
        ? <Typography variant="caption" color="success.main">Active</Typography>
        : <Typography variant="caption" color="text.disabled">Inactive</Typography> },
    { key: 'actions', label: '', align: 'right', sortable: false, width: 90,
      render: (s) => (
        <Stack direction="row" spacing={0.5} justifyContent="flex-end">
          <Tooltip title="Edit">
            <IconButton size="small" onClick={() => openEdit(s)}>
              <EditIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="Remove">
            <IconButton size="small" color="error" onClick={() => setDeleting(s)}>
              <DeleteIcon fontSize="small" />
            </IconButton>
          </Tooltip>
        </Stack>
      ) },
  ]

  if (error) return <ErrorState message={error} onRetry={reload} />

  return (
    <Box>
      <PageHeader
        title="Service catalogue"
        subtitle="The work you sell and what it normally costs"
        actions={
          <>
            <FormControlLabel
              control={<Switch checked={showInactive} size="small"
                               onChange={(e) => setShowInactive(e.target.checked)} />}
              label={<Typography variant="body2">Show inactive</Typography>}
            />
            <SearchField value={query} onChange={setQuery} placeholder="Search services" />
            <Button variant="contained" startIcon={<AddIcon />} onClick={openCreate}>
              New service
            </Button>
          </>
        }
      />

      <DataTable
        columns={columns} rows={filtered} loading={loading}
        getRowKey={(s) => s.id}
        initialSort={{ key: 'category', direction: 'asc' }}
        emptyTitle={query ? 'No services matched' : 'The catalogue is empty'}
        emptyDescription="Services here appear as a pick list on job cards, quotations and invoices."
      />

      <FormDialog
        open={dialogOpen}
        title={editing ? `Edit ${editing.name}` : 'New service'}
        onClose={() => setDialogOpen(false)}
        onSubmit={save}
        busy={busy}
        submitDisabled={!form.name.trim()}
      >
        {formError && <Typography color="error" variant="body2">{formError}</Typography>}
        <TextField
          label="Service name" value={form.name} required autoFocus fullWidth
          onChange={(e) => setForm({ ...form, name: e.target.value })}
        />
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Category" value={form.category} fullWidth select
            onChange={(e) => setForm({ ...form, category: e.target.value })}
          >
            {categories.map((c) => <MenuItem key={c} value={c}>{c}</MenuItem>)}
          </TextField>
          <TextField
            label="Charged per" value={form.unit} fullWidth select
            onChange={(e) => setForm({ ...form, unit: e.target.value })}
          >
            {UNITS.map((u) => <MenuItem key={u} value={u}>{u}</MenuItem>)}
          </TextField>
        </Stack>
        <TextField
          label="Default price" value={form.defaultPrice} fullWidth type="number"
          onChange={(e) => setForm({ ...form, defaultPrice: e.target.value })}
          helperText="You can always override this on an individual job."
        />
        <TextField
          label="Description" value={form.description} fullWidth multiline minRows={2}
          onChange={(e) => setForm({ ...form, description: e.target.value })}
        />
        <FormControlLabel
          control={<Switch checked={form.active}
                           onChange={(e) => setForm({ ...form, active: e.target.checked })} />}
          label="Available to sell"
        />
      </FormDialog>

      <ConfirmDialog
        open={Boolean(deleting)}
        title="Remove this service?"
        message={deleting
          ? `${deleting.name} will be removed from the catalogue. If it has been used on a job card it will be deactivated instead, so your history stays intact.`
          : ''}
        confirmLabel="Remove" destructive busy={busy}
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
