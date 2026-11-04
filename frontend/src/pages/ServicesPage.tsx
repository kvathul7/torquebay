import {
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
