import {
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
