import {
  Alert, Box, Button, IconButton, MenuItem, Stack, TextField, Tooltip, Typography,
} from '@mui/material'
import Grid from '@mui/material/Grid2'
import AddIcon from '@mui/icons-material/Add'
import EditIcon from '@mui/icons-material/EditOutlined'
import PaymentsIcon from '@mui/icons-material/PaymentsOutlined'
import { useMemo, useState } from 'react'
import { api, errorMessage } from '../api/client'
import type { PaymentMode, Supplier } from '../api/types'
import { useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { DataTable, type Column } from '../components/DataTable'
import { SearchField } from '../components/SearchField'
import { FormDialog } from '../components/FormDialog'
import { StatCard } from '../components/StatCard'
import { ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { isoToday, money } from '../util/format'

interface SupplierDetail {
  supplier: Supplier
  outstanding: number
}

const BLANK = {
  name: '', contactPerson: '', phone: '', email: '',
  address: '', gstNo: '', notes: '', active: true,
}

export function SuppliersPage() {
  const [query, setQuery] = useState('')
  const [dialogOpen, setDialogOpen] = useState(false)
  const [editing, setEditing] = useState<Supplier | null>(null)
  const [form, setForm] = useState({ ...BLANK })
  const [formError, setFormError] = useState('')
  const [busy, setBusy] = useState(false)

  const [payOpen, setPayOpen] = useState(false)
  const [paySupplier, setPaySupplier] = useState<Supplier | null>(null)
  const [payAmount, setPayAmount] = useState('')
  const [payMode, setPayMode] = useState<PaymentMode>('CASH')
  const [payDate, setPayDate] = useState(isoToday())
  const [payRef, setPayRef] = useState('')
  const [payError, setPayError] = useState('')

  const { items, loading, error, reload } = useApiList<Supplier>('/suppliers',
    { activeOnly: false })
  const { items: owing, reload: reloadOwing } =
    useApiList<SupplierDetail>('/suppliers/outstanding')
  const { items: modes } = useApiList<{ value: PaymentMode; label: string }>('/payments/modes')
  const toast = useToast()

  const filtered = useMemo(() => {
    const term = query.trim().toLowerCase()
    if (!term) return items
    return items.filter((s) =>
      s.name.toLowerCase().includes(term)
      || (s.contactPerson ?? '').toLowerCase().includes(term)
      || (s.phone ?? '').includes(term))
  }, [items, query])

  const owedBy = (id: number) =>
    Number(owing.find((o) => o.supplier.id === id)?.outstanding ?? 0)

  const totalOwed = owing.reduce((s, o) => s + Number(o.outstanding), 0)

  const openCreate = () => {
    setEditing(null); setForm({ ...BLANK }); setFormError(''); setDialogOpen(true)
  }

  const openEdit = (s: Supplier) => {
    setEditing(s)
    setForm({
      name: s.name, contactPerson: s.contactPerson ?? '', phone: s.phone ?? '',
      email: s.email ?? '', address: s.address ?? '', gstNo: s.gstNo ?? '',
      notes: s.notes ?? '', active: s.active,
    })
    setFormError('')
    setDialogOpen(true)
  }

  const save = async () => {
    setFormError('')
    setBusy(true)
    try {
      if (editing) {
        await api.put(`/suppliers/${editing.id}`, form)
        toast.success(`${form.name} updated.`)
      } else {
        await api.post('/suppliers', form)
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

  const openPay = (s: Supplier) => {
    setPaySupplier(s)
    setPayAmount(String(owedBy(s.id) || ''))
    setPayMode('CASH')
    setPayDate(isoToday())
    setPayRef('')
    setPayError('')
    setPayOpen(true)
  }

  const pay = async () => {
    if (!paySupplier) return
    setPayError('')
    setBusy(true)
    try {
      await api.post('/supplier-payments', {
        supplierId: paySupplier.id,
        amount: Number(payAmount),
        paymentMode: payMode,
        paymentDate: payDate,
        referenceNo: payRef || null,
      })
      toast.success(`${money(Number(payAmount))} paid to ${paySupplier.name}.`)
      setPayOpen(false)
      reload()
      reloadOwing()
    } catch (e) {
      setPayError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const columns: Column<Supplier>[] = [
    { key: 'name', label: 'Supplier', value: (s) => s.name,
      render: (s) => (
        <Stack>
          <Typography variant="body2" fontWeight={600}>{s.name}</Typography>
          <Typography variant="caption" color="text.secondary">
            {s.contactPerson ?? ''}{s.active ? '' : '  -  inactive'}
          </Typography>
        </Stack>
      ) },
    { key: 'phone', label: 'Phone', value: (s) => s.phone ?? '',
      render: (s) => s.phone ?? '-' },
    { key: 'email', label: 'Email', value: (s) => s.email ?? '', hideBelow: 'md',
      render: (s) => s.email ?? '-' },
    { key: 'gst', label: 'GSTIN', value: (s) => s.gstNo ?? '', hideBelow: 'lg',
      render: (s) => s.gstNo ?? '-' },
    { key: 'owed', label: 'We owe', align: 'right', value: (s) => owedBy(s.id),
      render: (s) => {
        const amount = owedBy(s.id)
        return (
          <Typography
            variant="body2" fontWeight={amount > 0 ? 700 : 400}
            color={amount > 0 ? 'error.main' : 'text.secondary'}
          >
            {money(amount)}
          </Typography>
        )
      } },
    { key: 'actions', label: '', align: 'right', sortable: false, width: 90,
      render: (s) => (
        <Stack direction="row" spacing={0.5} justifyContent="flex-end">
          {owedBy(s.id) > 0 && (
            <Tooltip title="Pay supplier">
              <IconButton size="small" color="primary" onClick={() => openPay(s)}>
                <PaymentsIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          )}
          <Tooltip title="Edit">
            <IconButton size="small" onClick={() => openEdit(s)}>
              <EditIcon fontSize="small" />
            </IconButton>
          </Tooltip>
        </Stack>
      ) },
  ]

  if (error) return <ErrorState message={error} onRetry={reload} />

  return (
    <Box>
      <PageHeader
        title="Suppliers"
        subtitle={`${items.length} supplier${items.length === 1 ? '' : 's'}`}
        actions={
          <>
            <SearchField value={query} onChange={setQuery} placeholder="Name or phone" />
            <Button variant="contained" startIcon={<AddIcon />} onClick={openCreate}>
              New supplier
            </Button>
          </>
        }
      />

      <Grid container spacing={2} sx={{ mb: 3 }}>
        <Grid size={{ xs: 12, sm: 6 }}>
          <StatCard
            label="Total payable" value={money(totalOwed)}
            tone={totalOwed > 0 ? 'error' : 'default'}
            hint={`${owing.length} supplier(s) with a balance`}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6 }}>
          <StatCard label="Active suppliers" value={items.filter((s) => s.active).length} />
        </Grid>
      </Grid>

      <DataTable
        columns={columns} rows={filtered} loading={loading}
        getRowKey={(s) => s.id}
        initialSort={{ key: 'name', direction: 'asc' }}
        emptyTitle={query ? 'No suppliers matched' : 'No suppliers yet'}
        emptyDescription="Add the shops you buy film, LEDs and accessories from, then record purchases against them."
        emptyAction={!query
          ? <Button variant="contained" onClick={openCreate}>Add a supplier</Button>
          : undefined}
      />

      <FormDialog
        open={dialogOpen}
        title={editing ? `Edit ${editing.name}` : 'New supplier'}
        onClose={() => setDialogOpen(false)}
        onSubmit={save}
        busy={busy}
        submitDisabled={!form.name.trim()}
      >
        {formError && <Alert severity="error">{formError}</Alert>}
        <TextField
          label="Supplier name" value={form.name} required autoFocus fullWidth
          onChange={(e) => setForm({ ...form, name: e.target.value })}
        />
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Contact person" value={form.contactPerson} fullWidth
            onChange={(e) => setForm({ ...form, contactPerson: e.target.value })}
          />
          <TextField
            label="Phone" value={form.phone} fullWidth
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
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
        <TextField
          label="GSTIN" value={form.gstNo} fullWidth
          onChange={(e) => setForm({ ...form, gstNo: e.target.value.toUpperCase() })}
        />
        <TextField
          label="Notes" value={form.notes} fullWidth multiline minRows={2}
          onChange={(e) => setForm({ ...form, notes: e.target.value })}
          helperText="Credit terms, delivery times, who to ask for."
        />
      </FormDialog>

      <FormDialog
        open={payOpen}
        title={paySupplier ? `Pay ${paySupplier.name}` : ''}
        onClose={() => setPayOpen(false)}
        onSubmit={pay}
        busy={busy}
        maxWidth="xs"
        submitLabel="Record payment"
        submitDisabled={!(Number(payAmount) > 0)}
      >
        {payError && <Alert severity="error">{payError}</Alert>}
        {paySupplier && (
          <Alert severity="info">
            Outstanding: <strong>{money(owedBy(paySupplier.id))}</strong>
          </Alert>
        )}
        <TextField
          label="Amount" value={payAmount} type="number" required autoFocus fullWidth
          onChange={(e) => setPayAmount(e.target.value)}
        />
        <TextField
          select label="Mode" value={payMode} fullWidth
          onChange={(e) => setPayMode(e.target.value as PaymentMode)}
        >
          {modes.map((m) => <MenuItem key={m.value} value={m.value}>{m.label}</MenuItem>)}
        </TextField>
        <TextField
          label="Date" type="date" value={payDate} fullWidth
          onChange={(e) => setPayDate(e.target.value)}
          slotProps={{ inputLabel: { shrink: true } }}
        />
        <TextField
          label="Reference" value={payRef} fullWidth
          onChange={(e) => setPayRef(e.target.value)}
        />
      </FormDialog>
    </Box>
  )
}
