import {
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
        submitDisabled={!form.name.trim() || form.phone.replace(/\D/g, '').length < 7}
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
