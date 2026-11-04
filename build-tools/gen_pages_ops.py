"""Generates inventory, supplier, purchase, employee, attendance and expense pages."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent / "frontend"

FILES = {}

FILES["src/pages/InventoryPage.tsx"] = '''import {
  Alert, Autocomplete, Box, Button, Chip, Grid, IconButton, MenuItem, Stack, Tab, Tabs,
  TextField, Tooltip, Typography,
} from '@mui/material'
import AddIcon from '@mui/icons-material/Add'
import EditIcon from '@mui/icons-material/EditOutlined'
import TuneIcon from '@mui/icons-material/TuneOutlined'
import BlockIcon from '@mui/icons-material/BlockOutlined'
import { useState } from 'react'
import { api, errorMessage } from '../api/client'
import type {
  Product, StockMovement, StockMovementType, Supplier,
} from '../api/types'
import { useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { DataTable, type Column } from '../components/DataTable'
import { SearchField } from '../components/SearchField'
import { FormDialog } from '../components/FormDialog'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { StatCard } from '../components/StatCard'
import { StatusChip } from '../components/StatusChip'
import { ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { useAuth } from '../auth/AuthContext'
import { formatDateTime, money, quantity } from '../util/format'

const MOVEMENT_TYPES: StockMovementType[] =
  ['PURCHASE', 'RETURN', 'DAMAGE', 'ADJUSTMENT', 'OPENING']

const BLANK = {
  sku: '', name: '', category: 'Other', unit: 'PCS',
  purchasePrice: '', sellingPrice: '', reorderLevel: '0',
  supplierId: null as number | null, hsnCode: '', active: true, openingStock: '',
}

export function InventoryPage() {
  const [tab, setTab] = useState(0)
  const [query, setQuery] = useState('')

  const [dialogOpen, setDialogOpen] = useState(false)
  const [editing, setEditing] = useState<Product | null>(null)
  const [form, setForm] = useState({ ...BLANK })
  const [formError, setFormError] = useState('')
  const [busy, setBusy] = useState(false)
  const [deactivating, setDeactivating] = useState<Product | null>(null)

  const [adjustOpen, setAdjustOpen] = useState(false)
  const [adjustProduct, setAdjustProduct] = useState<Product | null>(null)
  const [adjustType, setAdjustType] = useState<StockMovementType>('PURCHASE')
  const [adjustQty, setAdjustQty] = useState('')
  const [adjustCost, setAdjustCost] = useState('')
  const [adjustNote, setAdjustNote] = useState('')
  const [adjustError, setAdjustError] = useState('')

  const { items: products, loading, error, reload } =
    useApiList<Product>('/inventory/products', query.trim() ? { q: query.trim() } : undefined)
  const { items: lowStock, reload: reloadLow } = useApiList<Product>('/inventory/low-stock')
  const { items: movements, reload: reloadMovements } =
    useApiList<StockMovement>('/inventory/movements')
  const { items: units } = useApiList<string>('/inventory/units')
  const { items: categories } = useApiList<string>('/inventory/categories')
  const { can } = useAuth()
  const { items: suppliers } = useApiList<Supplier>('/suppliers', undefined, can('manageSuppliers'))
  const toast = useToast()

  const refreshAll = () => { reload(); reloadLow(); reloadMovements() }

  const valueAtCost = products.filter((p) => p.active)
    .reduce((s, p) => s + Number(p.stockQuantity) * Number(p.purchasePrice), 0)
  const valueAtSelling = products.filter((p) => p.active)
    .reduce((s, p) => s + Number(p.stockQuantity) * Number(p.sellingPrice), 0)

  const openCreate = () => {
    setEditing(null)
    setForm({ ...BLANK })
    setFormError('')
    setDialogOpen(true)
  }

  const openEdit = (p: Product) => {
    setEditing(p)
    setForm({
      sku: p.sku, name: p.name, category: p.category ?? 'Other', unit: p.unit,
      purchasePrice: String(p.purchasePrice), sellingPrice: String(p.sellingPrice),
      reorderLevel: String(p.reorderLevel), supplierId: p.supplierId ?? null,
      hsnCode: p.hsnCode ?? '', active: p.active, openingStock: '',
    })
    setFormError('')
    setDialogOpen(true)
  }

  const save = async () => {
    setFormError('')
    setBusy(true)
    const payload = {
      ...form,
      purchasePrice: Number(form.purchasePrice || 0),
      sellingPrice: Number(form.sellingPrice || 0),
      reorderLevel: Number(form.reorderLevel || 0),
      openingStock: form.openingStock ? Number(form.openingStock) : null,
    }
    try {
      if (editing) {
        await api.put(`/inventory/products/${editing.id}`, payload)
        toast.success(`${form.name} updated.`)
      } else {
        await api.post('/inventory/products', payload)
        toast.success(`${form.name} added to inventory.`)
      }
      setDialogOpen(false)
      refreshAll()
    } catch (e) {
      setFormError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const openAdjust = (p: Product) => {
    setAdjustProduct(p)
    setAdjustType('PURCHASE')
    setAdjustQty('')
    setAdjustCost(String(p.purchasePrice))
    setAdjustNote('')
    setAdjustError('')
    setAdjustOpen(true)
  }

  const adjust = async () => {
    if (!adjustProduct) return
    setAdjustError('')
    setBusy(true)
    try {
      await api.post('/inventory/movements', {
        productId: adjustProduct.id,
        movementType: adjustType,
        quantity: Number(adjustQty),
        unitCost: adjustCost ? Number(adjustCost) : null,
        notes: adjustNote || null,
      })
      toast.success('Stock movement recorded.')
      setAdjustOpen(false)
      refreshAll()
    } catch (e) {
      setAdjustError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const deactivate = async () => {
    if (!deactivating) return
    setBusy(true)
    try {
      await api.post(`/inventory/products/${deactivating.id}/deactivate`)
      toast.success(`${deactivating.name} deactivated.`)
      setDeactivating(null)
      refreshAll()
    } catch (e) {
      toast.error(errorMessage(e))
      setDeactivating(null)
    } finally {
      setBusy(false)
    }
  }

  const productColumns: Column<Product>[] = [
    { key: 'sku', label: 'SKU', value: (p) => p.sku,
      render: (p) => (
        <Typography variant="body2" sx={{ fontFamily: 'Consolas, monospace' }}>
          {p.sku}
        </Typography>
      ) },
    { key: 'name', label: 'Item', value: (p) => p.name,
      render: (p) => (
        <Stack>
          <Typography variant="body2" fontWeight={600}>{p.name}</Typography>
          <Typography variant="caption" color="text.secondary">
            {p.category ?? 'Other'}{p.active ? '' : '  -  inactive'}
          </Typography>
        </Stack>
      ) },
    { key: 'stock', label: 'On hand', align: 'right', value: (p) => Number(p.stockQuantity),
      render: (p) => {
        const low = Number(p.stockQuantity) <= Number(p.reorderLevel)
        return (
          <Stack alignItems="flex-end">
            <Typography
              variant="body2" fontWeight={700}
              color={Number(p.stockQuantity) <= 0 ? 'error.main'
                : low ? 'warning.main' : 'text.primary'}
            >
              {quantity(p.stockQuantity)} {p.unit}
            </Typography>
            {low && (
              <Chip
                label={Number(p.stockQuantity) <= 0 ? 'Out of stock' : 'Low'}
                color={Number(p.stockQuantity) <= 0 ? 'error' : 'warning'}
                size="small" sx={{ height: 17, fontSize: '0.6rem' }}
              />
            )}
          </Stack>
        )
      } },
    { key: 'reorder', label: 'Reorder at', align: 'right',
      value: (p) => Number(p.reorderLevel), hideBelow: 'lg',
      render: (p) => quantity(p.reorderLevel) },
    { key: 'cost', label: 'Cost', align: 'right', value: (p) => Number(p.purchasePrice),
      hideBelow: 'md', render: (p) => money(p.purchasePrice) },
    { key: 'selling', label: 'Selling', align: 'right', value: (p) => Number(p.sellingPrice),
      render: (p) => money(p.sellingPrice) },
    { key: 'value', label: 'Stock value', align: 'right', hideBelow: 'lg',
      value: (p) => Number(p.stockQuantity) * Number(p.purchasePrice),
      render: (p) => money(Number(p.stockQuantity) * Number(p.purchasePrice)) },
    { key: 'actions', label: '', align: 'right', sortable: false, width: 120,
      render: (p) => (
        <Stack direction="row" spacing={0.5} justifyContent="flex-end">
          <Tooltip title="Stock movement">
            <IconButton size="small" color="primary" onClick={() => openAdjust(p)}>
              <TuneIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="Edit">
            <IconButton size="small" onClick={() => openEdit(p)}>
              <EditIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          {p.active && (
            <Tooltip title="Deactivate">
              <IconButton size="small" color="warning" onClick={() => setDeactivating(p)}>
                <BlockIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          )}
        </Stack>
      ) },
  ]

  const productName = (id: number) =>
    products.find((p) => p.id === id)?.name ?? `Item ${id}`

  const movementColumns: Column<StockMovement>[] = [
    { key: 'when', label: 'When', value: (m) => m.createdAt,
      render: (m) => formatDateTime(m.createdAt) },
    { key: 'type', label: 'Movement', value: (m) => m.movementType,
      render: (m) => <StatusChip status={m.movementType} /> },
    { key: 'item', label: 'Item', value: (m) => productName(m.productId),
      render: (m) => productName(m.productId) },
    { key: 'qty', label: 'Quantity', align: 'right', value: (m) => Number(m.quantity),
      render: (m) => {
        const outward = m.movementType === 'CONSUMPTION' || m.movementType === 'DAMAGE'
        return (
          <Typography variant="body2" color={outward ? 'error.main' : 'success.main'}>
            {outward ? '-' : '+'}{quantity(m.quantity)}
          </Typography>
        )
      } },
    { key: 'balance', label: 'Balance after', align: 'right',
      value: (m) => Number(m.balanceAfter), render: (m) => quantity(m.balanceAfter) },
    { key: 'value', label: 'Value', align: 'right', hideBelow: 'md',
      value: (m) => Number(m.quantity) * Number(m.unitCost),
      render: (m) => money(Number(m.quantity) * Number(m.unitCost)) },
    { key: 'notes', label: 'Note', value: (m) => m.notes ?? '', hideBelow: 'lg',
      render: (m) => (
        <Typography variant="caption" color="text.secondary" noWrap sx={{ maxWidth: 240 }}>
          {m.notes ?? '-'}
        </Typography>
      ) },
    { key: 'by', label: 'By', value: (m) => m.createdBy ?? '', hideBelow: 'lg',
      render: (m) => m.createdBy ?? '-' },
  ]

  if (error) return <ErrorState message={error} onRetry={reload} />

  return (
    <Box>
      <PageHeader
        title="Inventory"
        subtitle={`${products.length} item${products.length === 1 ? '' : 's'} in the catalogue`}
        actions={
          <>
            <SearchField value={query} onChange={setQuery} placeholder="SKU, name or category" />
            <Button variant="contained" startIcon={<AddIcon />} onClick={openCreate}>
              New item
            </Button>
          </>
        }
      />

      <Grid container spacing={2} sx={{ mb: 3 }}>
        <Grid size={{ xs: 12, sm: 6, md: 3 }}>
          <StatCard label="Stock value at cost" value={money(valueAtCost)} tone="accent" />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, md: 3 }}>
          <StatCard label="Value at selling price" value={money(valueAtSelling)} />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, md: 3 }}>
          <StatCard
            label="Potential margin" value={money(valueAtSelling - valueAtCost)} tone="success"
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, md: 3 }}>
          <StatCard
            label="Needs reordering" value={lowStock.length}
            tone={lowStock.length > 0 ? 'warning' : 'default'}
            onClick={() => setTab(1)}
          />
        </Grid>
      </Grid>

      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2 }}>
        <Tab label={`All items (${products.length})`} />
        <Tab label={`Low stock (${lowStock.length})`} />
        <Tab label="Stock ledger" />
      </Tabs>

      {tab === 0 && (
        <DataTable
          columns={productColumns} rows={products} loading={loading}
          getRowKey={(p) => p.id}
          initialSort={{ key: 'name', direction: 'asc' }}
          emptyTitle={query ? 'No items matched' : 'No inventory yet'}
          emptyDescription="Add the films, LEDs and accessories you keep on the shelf, with their cost and selling price."
          emptyAction={!query
            ? <Button variant="contained" onClick={openCreate}>Add an item</Button>
            : undefined}
        />
      )}

      {tab === 1 && (
        <>
          {lowStock.length > 0 && (
            <Alert severity="warning" sx={{ mb: 2 }}>
              These items have fallen to or below their reorder level. Raise a purchase
              with your supplier to bring them back up.
            </Alert>
          )}
          <DataTable
            columns={productColumns} rows={lowStock}
            getRowKey={(p) => p.id}
            emptyTitle="Stock levels are healthy"
            emptyDescription="Nothing is at or below its reorder level."
          />
        </>
      )}

      {tab === 2 && (
        <DataTable
          columns={movementColumns} rows={movements}
          getRowKey={(m) => m.id}
          initialSort={{ key: 'when', direction: 'desc' }}
          emptyTitle="No stock movements yet"
          emptyDescription="Every receipt, issue, return and correction is recorded here with the resulting balance."
        />
      )}

      <FormDialog
        open={dialogOpen}
        title={editing ? `Edit ${editing.name}` : 'New inventory item'}
        onClose={() => setDialogOpen(false)}
        onSubmit={save}
        busy={busy}
        submitDisabled={!form.name.trim() || !form.sku.trim()}
      >
        {formError && <Alert severity="error">{formError}</Alert>}
        <TextField
          label="Item name" value={form.name} required autoFocus fullWidth
          onChange={(e) => setForm({ ...form, name: e.target.value })}
        />
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="SKU or part code" value={form.sku} required fullWidth
            onChange={(e) => setForm({ ...form, sku: e.target.value.toUpperCase() })}
          />
          <TextField
            label="Unit" value={form.unit} fullWidth select
            onChange={(e) => setForm({ ...form, unit: e.target.value })}
          >
            {units.map((u) => <MenuItem key={u} value={u}>{u}</MenuItem>)}
          </TextField>
        </Stack>
        <TextField
          label="Category" value={form.category} fullWidth select
          onChange={(e) => setForm({ ...form, category: e.target.value })}
        >
          {categories.map((c) => <MenuItem key={c} value={c}>{c}</MenuItem>)}
        </TextField>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Purchase price" value={form.purchasePrice} type="number" fullWidth
            onChange={(e) => setForm({ ...form, purchasePrice: e.target.value })}
            helperText="What you pay, per unit."
          />
          <TextField
            label="Selling price" value={form.sellingPrice} type="number" fullWidth
            onChange={(e) => setForm({ ...form, sellingPrice: e.target.value })}
            helperText="What the customer pays."
          />
        </Stack>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Reorder level" value={form.reorderLevel} type="number" fullWidth
            onChange={(e) => setForm({ ...form, reorderLevel: e.target.value })}
            helperText="You will be alerted at or below this."
          />
          {!editing && (
            <TextField
              label="Opening stock" value={form.openingStock} type="number" fullWidth
              onChange={(e) => setForm({ ...form, openingStock: e.target.value })}
              helperText="What is on the shelf right now."
            />
          )}
        </Stack>
        {can('manageSuppliers') && (
          <Autocomplete
            options={suppliers}
            getOptionLabel={(s) => s.name}
            value={suppliers.find((s) => s.id === form.supplierId) ?? null}
            onChange={(_, value) => setForm({ ...form, supplierId: value?.id ?? null })}
            renderInput={(params) => <TextField {...params} label="Usual supplier" />}
          />
        )}
        <TextField
          label="HSN code (optional)" value={form.hsnCode} fullWidth
          onChange={(e) => setForm({ ...form, hsnCode: e.target.value })}
        />
      </FormDialog>

      <FormDialog
        open={adjustOpen}
        title={adjustProduct ? `Stock movement: ${adjustProduct.name}` : ''}
        onClose={() => setAdjustOpen(false)}
        onSubmit={adjust}
        busy={busy}
        maxWidth="xs"
        submitLabel="Record movement"
        submitDisabled={!adjustQty}
      >
        {adjustError && <Alert severity="error">{adjustError}</Alert>}
        {adjustProduct && (
          <Alert severity="info">
            On hand now: <strong>
              {quantity(adjustProduct.stockQuantity)} {adjustProduct.unit}
            </strong>
          </Alert>
        )}
        <TextField
          select label="Movement type" value={adjustType} fullWidth autoFocus
          onChange={(e) => setAdjustType(e.target.value as StockMovementType)}
        >
          {MOVEMENT_TYPES.map((t) => (
            <MenuItem key={t} value={t}>
              {t === 'ADJUSTMENT' ? 'Correction (set exact balance)'
                : t.charAt(0) + t.slice(1).toLowerCase()}
            </MenuItem>
          ))}
        </TextField>
        <TextField
          label={adjustType === 'ADJUSTMENT' ? 'New balance on hand' : 'Quantity'}
          value={adjustQty} type="number" required fullWidth
          onChange={(e) => setAdjustQty(e.target.value)}
          helperText={adjustType === 'ADJUSTMENT'
            ? 'Enter what is actually on the shelf after a physical count.'
            : adjustType === 'DAMAGE' ? 'This reduces stock.' : 'This increases stock.'}
        />
        <TextField
          label="Unit cost" value={adjustCost} type="number" fullWidth
          onChange={(e) => setAdjustCost(e.target.value)}
        />
        <TextField
          label="Note" value={adjustNote} fullWidth
          onChange={(e) => setAdjustNote(e.target.value)}
          helperText="Why: physical count, creased film, returned to supplier."
        />
      </FormDialog>

      <ConfirmDialog
        open={Boolean(deactivating)}
        title="Deactivate this item?"
        message={deactivating
          ? `${deactivating.name} will stop appearing in pick lists, but its stock history stays intact. You can reactivate it by editing the item.`
          : ''}
        confirmLabel="Deactivate" busy={busy}
        onCancel={() => setDeactivating(null)}
        onConfirm={deactivate}
      />
    </Box>
  )
}
'''

FILES["src/pages/SuppliersPage.tsx"] = '''import {
  Alert, Box, Button, Grid, IconButton, MenuItem, Stack, TextField, Tooltip, Typography,
} from '@mui/material'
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
'''

FILES["src/pages/PurchasesPage.tsx"] = '''import {
  Alert, Autocomplete, Box, Button, Divider, FormControlLabel, Grid, IconButton,
  Stack, Switch, TextField, Typography,
} from '@mui/material'
import AddIcon from '@mui/icons-material/Add'
import DeleteIcon from '@mui/icons-material/DeleteOutline'
import { useState } from 'react'
import { api, errorMessage } from '../api/client'
import type { Product, Purchase, Supplier } from '../api/types'
import { useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { DataTable, type Column } from '../components/DataTable'
import { FormDialog } from '../components/FormDialog'
import { StatCard } from '../components/StatCard'
import { ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { formatDate, isoToday, money, quantity } from '../util/format'

interface ItemDraft {
  productId: number | null
  description: string
  quantity: string
  unitPrice: string
}

export function PurchasesPage() {
  const [dialogOpen, setDialogOpen] = useState(false)
  const [supplierId, setSupplierId] = useState<number | null>(null)
  const [purchaseDate, setPurchaseDate] = useState(isoToday())
  const [billNo, setBillNo] = useState('')
  const [tax, setTax] = useState('0')
  const [paid, setPaid] = useState('0')
  const [notes, setNotes] = useState('')
  const [receive, setReceive] = useState(true)
  const [lines, setLines] = useState<ItemDraft[]>([])
  const [formError, setFormError] = useState('')
  const [busy, setBusy] = useState(false)

  const { items, loading, error, reload } = useApiList<Purchase>('/purchases')
  const { items: suppliers } = useApiList<Supplier>('/suppliers')
  const { items: products, reload: reloadProducts } =
    useApiList<Product>('/inventory/products')
  const toast = useToast()

  const supplierName = (id: number) => suppliers.find((s) => s.id === id)?.name ?? `#${id}`

  const subtotal = lines.reduce(
    (s, l) => s + Number(l.quantity || 1) * Number(l.unitPrice || 0), 0)
  const total = subtotal + Number(tax || 0)

  const openCreate = () => {
    setSupplierId(null); setPurchaseDate(isoToday()); setBillNo('')
    setTax('0'); setPaid('0'); setNotes(''); setReceive(true)
    setLines([{ productId: null, description: '', quantity: '1', unitPrice: '' }])
    setFormError('')
    setDialogOpen(true)
  }

  const update = (index: number, patch: Partial<ItemDraft>) =>
    setLines(lines.map((l, i) => (i === index ? { ...l, ...patch } : l)))

  const save = async () => {
    setFormError('')
    setBusy(true)
    try {
      const { data } = await api.post('/purchases', {
        supplierId,
        purchaseDate,
        supplierBillNo: billNo || null,
        taxAmount: Number(tax || 0),
        amountPaid: Number(paid || 0),
        notes: notes || null,
        receiveIntoStock: receive,
        items: lines
          .filter((l) => l.productId || l.description.trim())
          .map((l) => ({
            productId: l.productId,
            description: l.description || null,
            quantity: Number(l.quantity || 1),
            unitPrice: Number(l.unitPrice || 0),
          })),
      })
      toast.success(`Purchase ${data.purchaseNumber} recorded.`)
      setDialogOpen(false)
      reload()
      reloadProducts()
    } catch (e) {
      setFormError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const totals = items.reduce(
    (acc, p) => ({
      spent: acc.spent + Number(p.total),
      owed: acc.owed + Number(p.balanceDue),
    }),
    { spent: 0, owed: 0 },
  )

  const columns: Column<Purchase>[] = [
    { key: 'number', label: 'Purchase', value: (p) => p.purchaseNumber,
      render: (p) => (
        <Typography variant="body2" fontWeight={700}>{p.purchaseNumber}</Typography>
      ) },
    { key: 'date', label: 'Date', value: (p) => p.purchaseDate,
      render: (p) => formatDate(p.purchaseDate) },
    { key: 'supplier', label: 'Supplier', value: (p) => supplierName(p.supplierId),
      render: (p) => supplierName(p.supplierId) },
    { key: 'bill', label: 'Their bill no.', value: (p) => p.supplierBillNo ?? '',
      hideBelow: 'md', render: (p) => p.supplierBillNo ?? '-' },
    { key: 'subtotal', label: 'Subtotal', align: 'right', value: (p) => Number(p.subtotal),
      hideBelow: 'lg', render: (p) => money(p.subtotal) },
    { key: 'total', label: 'Total', align: 'right', value: (p) => Number(p.total),
      render: (p) => money(p.total) },
    { key: 'paid', label: 'Paid', align: 'right', value: (p) => Number(p.amountPaid),
      hideBelow: 'md', render: (p) => money(p.amountPaid) },
    { key: 'balance', label: 'Balance', align: 'right', value: (p) => Number(p.balanceDue),
      render: (p) => (
        <Typography
          variant="body2" fontWeight={Number(p.balanceDue) > 0 ? 700 : 400}
          color={Number(p.balanceDue) > 0 ? 'error.main' : 'success.main'}
        >
          {money(p.balanceDue)}
        </Typography>
      ) },
  ]

  if (error) return <ErrorState message={error} onRetry={reload} />

  return (
    <Box>
      <PageHeader
        title="Purchases"
        subtitle="Stock bought in, and what is still owed for it"
        actions={
          <Button variant="contained" startIcon={<AddIcon />} onClick={openCreate}>
            Record purchase
          </Button>
        }
      />

      <Grid container spacing={2} sx={{ mb: 3 }}>
        <Grid size={{ xs: 12, sm: 4 }}>
          <StatCard label="Purchases recorded" value={items.length} />
        </Grid>
        <Grid size={{ xs: 12, sm: 4 }}>
          <StatCard label="Total spent" value={money(totals.spent)} tone="accent" />
        </Grid>
        <Grid size={{ xs: 12, sm: 4 }}>
          <StatCard
            label="Still owed to suppliers" value={money(totals.owed)}
            tone={totals.owed > 0 ? 'error' : 'default'}
          />
        </Grid>
      </Grid>

      <DataTable
        columns={columns} rows={items} loading={loading}
        getRowKey={(p) => p.id}
        initialSort={{ key: 'number', direction: 'desc' }}
        emptyTitle="No purchases recorded"
        emptyDescription="Recording a purchase receives the stock and updates each item's cost price in one step."
        emptyAction={<Button variant="contained" onClick={openCreate}>Record a purchase</Button>}
      />

      <FormDialog
        open={dialogOpen}
        title="Record a purchase"
        onClose={() => setDialogOpen(false)}
        onSubmit={save}
        busy={busy}
        maxWidth="md"
        submitLabel="Record purchase"
        submitDisabled={!supplierId || lines.every((l) => !l.productId && !l.description.trim())}
      >
        {formError && <Alert severity="error">{formError}</Alert>}

        <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
          <Autocomplete
            sx={{ flex: 1 }}
            options={suppliers}
            getOptionLabel={(s) => s.name}
            value={suppliers.find((s) => s.id === supplierId) ?? null}
            onChange={(_, value) => setSupplierId(value?.id ?? null)}
            renderInput={(params) => <TextField {...params} label="Supplier" required autoFocus />}
          />
          <TextField
            label="Date" type="date" value={purchaseDate} sx={{ width: { md: 170 } }}
            onChange={(e) => setPurchaseDate(e.target.value)}
            slotProps={{ inputLabel: { shrink: true }, htmlInput: { max: isoToday() } }}
          />
          <TextField
            label="Their bill number" value={billNo} sx={{ width: { md: 190 } }}
            onChange={(e) => setBillNo(e.target.value)}
          />
        </Stack>

        <Divider textAlign="left">
          <Typography variant="overline" color="text.secondary">Items received</Typography>
        </Divider>

        <Stack spacing={1}>
          {lines.map((line, index) => (
            <Stack key={index} direction={{ xs: 'column', md: 'row' }} spacing={1}
                   alignItems={{ md: 'flex-start' }}>
              <Autocomplete
                sx={{ flex: 1 }}
                options={products}
                getOptionLabel={(p) =>
                  `${p.name} (${p.sku}) - ${quantity(p.stockQuantity)} ${p.unit}`}
                value={products.find((p) => p.id === line.productId) ?? null}
                onChange={(_, value) => update(index, {
                  productId: value?.id ?? null,
                  description: value?.name ?? line.description,
                  unitPrice: value ? String(value.purchasePrice) : line.unitPrice,
                })}
                renderInput={(params) => <TextField {...params} label="Inventory item" />}
              />
              <TextField
                label="Description" value={line.description} sx={{ flex: 1 }}
                onChange={(e) => update(index, { description: e.target.value })}
              />
              <TextField
                label="Qty" value={line.quantity} type="number"
                sx={{ width: { xs: '100%', md: 86 } }}
                onChange={(e) => update(index, { quantity: e.target.value })}
              />
              <TextField
                label="Unit price" value={line.unitPrice} type="number"
                sx={{ width: { xs: '100%', md: 120 } }}
                onChange={(e) => update(index, { unitPrice: e.target.value })}
              />
              <Box sx={{ width: { xs: '100%', md: 116 }, pt: { md: 1 } }}>
                <Typography variant="body2" align="right" fontWeight={600}>
                  {money(Number(line.quantity || 1) * Number(line.unitPrice || 0))}
                </Typography>
              </Box>
              <IconButton onClick={() => setLines(lines.filter((_, i) => i !== index))}
                          sx={{ mt: { md: 0.25 } }}>
                <DeleteIcon fontSize="small" />
              </IconButton>
            </Stack>
          ))}
          <Button
            size="small" sx={{ alignSelf: 'flex-start' }}
            onClick={() => setLines([...lines,
              { productId: null, description: '', quantity: '1', unitPrice: '' }])}
          >
            Add another item
          </Button>
        </Stack>

        <FormControlLabel
          control={<Switch checked={receive} onChange={(e) => setReceive(e.target.checked)} />}
          label={
            <Stack>
              <Typography variant="body2">Receive these items into stock now</Typography>
              <Typography variant="caption" color="text.secondary">
                Also updates each item's cost price to what you just paid.
              </Typography>
            </Stack>
          }
        />

        <Divider />

        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Tax amount" value={tax} type="number" fullWidth
            onChange={(e) => setTax(e.target.value)}
          />
          <TextField
            label="Paid now" value={paid} type="number" fullWidth
            onChange={(e) => setPaid(e.target.value)}
            helperText={`Total is ${money(total)}. The rest becomes a supplier balance.`}
            error={Number(paid || 0) > total}
          />
        </Stack>

        <Box sx={{ maxWidth: 320, ml: 'auto' }}>
          <Stack direction="row" justifyContent="space-between">
            <Typography variant="body2" color="text.secondary">Subtotal</Typography>
            <Typography variant="body2">{money(subtotal)}</Typography>
          </Stack>
          <Stack direction="row" justifyContent="space-between">
            <Typography variant="body2" color="text.secondary">Tax</Typography>
            <Typography variant="body2">{money(Number(tax || 0))}</Typography>
          </Stack>
          <Stack direction="row" justifyContent="space-between">
            <Typography variant="subtitle2">Total</Typography>
            <Typography variant="subtitle2">{money(total)}</Typography>
          </Stack>
          <Stack direction="row" justifyContent="space-between">
            <Typography variant="subtitle2">Balance due</Typography>
            <Typography variant="subtitle2" color="error.main">
              {money(Math.max(total - Number(paid || 0), 0))}
            </Typography>
          </Stack>
        </Box>

        <TextField
          label="Notes" value={notes} fullWidth multiline minRows={2}
          onChange={(e) => setNotes(e.target.value)}
        />
      </FormDialog>
    </Box>
  )
}
'''

FILES["src/pages/EmployeesPage.tsx"] = '''import {
  Alert, Box, Button, Chip, Grid, IconButton, MenuItem, Stack, Tab, Tabs, Table,
  TableBody, TableCell, TableHead, TableRow, TextField, Tooltip, Typography,
} from '@mui/material'
import AddIcon from '@mui/icons-material/Add'
import EditIcon from '@mui/icons-material/EditOutlined'
import SavingsIcon from '@mui/icons-material/SavingsOutlined'
import StarIcon from '@mui/icons-material/StarOutline'
import { useState } from 'react'
import { api, errorMessage } from '../api/client'
import type { Employee, LeaveRequest, SalarySlip } from '../api/types'
import { useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { DataTable, type Column } from '../components/DataTable'
import { SectionCard } from '../components/SectionCard'
import { FormDialog } from '../components/FormDialog'
import { StatCard } from '../components/StatCard'
import { StatusChip } from '../components/StatusChip'
import { ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { formatDate, isoToday, money } from '../util/format'

const BLANK = {
  employeeCode: '', name: '', phone: '', designation: '', joinDate: '',
  monthlySalary: '', commissionPercent: '0', address: '', notes: '', active: true,
}

const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June',
                'July', 'August', 'September', 'October', 'November', 'December']

export function EmployeesPage() {
  const [tab, setTab] = useState(0)
  const now = new Date()
  const [year, setYear] = useState(now.getFullYear())
  const [month, setMonth] = useState(now.getMonth() + 1)

  const [dialogOpen, setDialogOpen] = useState(false)
  const [editing, setEditing] = useState<Employee | null>(null)
  const [form, setForm] = useState({ ...BLANK })
  const [formError, setFormError] = useState('')
  const [busy, setBusy] = useState(false)

  const [moneyOpen, setMoneyOpen] = useState(false)
  const [moneyKind, setMoneyKind] = useState<'advance' | 'incentive'>('advance')
  const [moneyEmployee, setMoneyEmployee] = useState<Employee | null>(null)
  const [moneyAmount, setMoneyAmount] = useState('')
  const [moneyDate, setMoneyDate] = useState(isoToday())
  const [moneyNote, setMoneyNote] = useState('')
  const [moneyError, setMoneyError] = useState('')

  const { items, loading, error, reload } =
    useApiList<Employee>('/employees', { activeOnly: false })
  const { items: designations } = useApiList<string>('/employees/designations')
  const { items: slips, reload: reloadSlips } =
    useApiList<SalarySlip>('/salary-report', { year, month }, tab === 1)
  const { items: leaves, reload: reloadLeaves } =
    useApiList<LeaveRequest>('/leaves', undefined, tab === 2)
  const toast = useToast()

  const employeeName = (id: number) => items.find((e) => e.id === id)?.name ?? `#${id}`

  const openCreate = () => {
    setEditing(null); setForm({ ...BLANK }); setFormError(''); setDialogOpen(true)
  }

  const openEdit = (e: Employee) => {
    setEditing(e)
    setForm({
      employeeCode: e.employeeCode, name: e.name, phone: e.phone ?? '',
      designation: e.designation ?? '', joinDate: e.joinDate ?? '',
      monthlySalary: String(e.monthlySalary),
      commissionPercent: String(e.commissionPercent),
      address: e.address ?? '', notes: e.notes ?? '', active: e.active,
    })
    setFormError('')
    setDialogOpen(true)
  }

  const save = async () => {
    setFormError('')
    setBusy(true)
    const payload = {
      ...form,
      joinDate: form.joinDate || null,
      monthlySalary: Number(form.monthlySalary || 0),
      commissionPercent: Number(form.commissionPercent || 0),
      employeeCode: form.employeeCode || null,
    }
    try {
      if (editing) {
        await api.put(`/employees/${editing.id}`, payload)
        toast.success(`${form.name} updated.`)
      } else {
        await api.post('/employees', payload)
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

  const openMoney = (employee: Employee, kind: 'advance' | 'incentive') => {
    setMoneyEmployee(employee)
    setMoneyKind(kind)
    setMoneyAmount('')
    setMoneyDate(isoToday())
    setMoneyNote('')
    setMoneyError('')
    setMoneyOpen(true)
  }

  const saveMoney = async () => {
    if (!moneyEmployee) return
    setMoneyError('')
    setBusy(true)
    try {
      if (moneyKind === 'advance') {
        await api.post('/salary-advances', {
          employeeId: moneyEmployee.id,
          amount: Number(moneyAmount),
          advanceDate: moneyDate,
          notes: moneyNote || null,
        })
        toast.success(`${money(Number(moneyAmount))} advanced to ${moneyEmployee.name}.`)
      } else {
        await api.post('/incentives', {
          employeeId: moneyEmployee.id,
          amount: Number(moneyAmount),
          incentiveDate: moneyDate,
          reason: moneyNote || null,
        })
        toast.success(`${money(Number(moneyAmount))} incentive recorded.`)
      }
      setMoneyOpen(false)
      reloadSlips()
    } catch (e) {
      setMoneyError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const decideLeave = async (id: number, decision: 'APPROVED' | 'REJECTED') => {
    try {
      await api.post(`/leaves/${id}/decide`, { decision })
      toast.success(`Leave ${decision.toLowerCase()}.`)
      reloadLeaves()
    } catch (e) {
      toast.error(errorMessage(e))
    }
  }

  const columns: Column<Employee>[] = [
    { key: 'code', label: 'Code', value: (e) => e.employeeCode,
      render: (e) => (
        <Typography variant="body2" sx={{ fontFamily: 'Consolas, monospace' }}>
          {e.employeeCode}
        </Typography>
      ) },
    { key: 'name', label: 'Name', value: (e) => e.name,
      render: (e) => (
        <Stack>
          <Typography variant="body2" fontWeight={600}>{e.name}</Typography>
          <Typography variant="caption" color="text.secondary">
            {e.designation ?? ''}{e.active ? '' : '  -  inactive'}
          </Typography>
        </Stack>
      ) },
    { key: 'phone', label: 'Phone', value: (e) => e.phone ?? '',
      render: (e) => e.phone ?? '-', hideBelow: 'sm' },
    { key: 'joined', label: 'Joined', value: (e) => e.joinDate ?? '', hideBelow: 'md',
      render: (e) => formatDate(e.joinDate) },
    { key: 'salary', label: 'Monthly salary', align: 'right',
      value: (e) => Number(e.monthlySalary), render: (e) => money(e.monthlySalary) },
    { key: 'commission', label: 'Commission', align: 'right', hideBelow: 'lg',
      value: (e) => Number(e.commissionPercent),
      render: (e) => `${e.commissionPercent}%` },
    { key: 'actions', label: '', align: 'right', sortable: false, width: 120,
      render: (e) => (
        <Stack direction="row" spacing={0.5} justifyContent="flex-end">
          <Tooltip title="Give an advance">
            <IconButton size="small" onClick={() => openMoney(e, 'advance')}>
              <SavingsIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="Give an incentive">
            <IconButton size="small" color="primary" onClick={() => openMoney(e, 'incentive')}>
              <StarIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="Edit">
            <IconButton size="small" onClick={() => openEdit(e)}>
              <EditIcon fontSize="small" />
            </IconButton>
          </Tooltip>
        </Stack>
      ) },
  ]

  if (error) return <ErrorState message={error} onRetry={reload} />

  const payroll = slips.reduce((s, r) => s + Number(r.netPayable), 0)

  return (
    <Box>
      <PageHeader
        title="Team"
        subtitle={`${items.filter((e) => e.active).length} active of ${items.length} on record`}
        actions={
          <Button variant="contained" startIcon={<AddIcon />} onClick={openCreate}>
            New employee
          </Button>
        }
      />

      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2 }}>
        <Tab label="Staff" />
        <Tab label="Salary run" />
        <Tab label={`Leave requests (${leaves.filter((l) => l.status === 'PENDING').length})`} />
      </Tabs>

      {tab === 0 && (
        <DataTable
          columns={columns} rows={items} loading={loading}
          getRowKey={(e) => e.id}
          initialSort={{ key: 'name', direction: 'asc' }}
          emptyTitle="No employees yet"
          emptyDescription="Add your technicians so work can be assigned and commission tracked."
          emptyAction={<Button variant="contained" onClick={openCreate}>Add an employee</Button>}
        />
      )}

      {tab === 1 && (
        <Box>
          <Grid container spacing={2} sx={{ mb: 2 }}>
            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <TextField
                select label="Month" value={month} fullWidth size="small"
                onChange={(e) => setMonth(Number(e.target.value))}
              >
                {MONTHS.map((m, i) => (
                  <MenuItem key={m} value={i + 1}>{m}</MenuItem>
                ))}
              </TextField>
            </Grid>
            <Grid size={{ xs: 12, sm: 6, md: 3 }}>
              <TextField
                label="Year" type="number" value={year} fullWidth size="small"
                onChange={(e) => setYear(Number(e.target.value))}
              />
            </Grid>
            <Grid size={{ xs: 12, md: 6 }}>
              <StatCard
                label={`Payroll for ${MONTHS[month - 1]} ${year}`}
                value={money(payroll)} tone="accent"
                hint={`${slips.length} employee(s)`}
              />
            </Grid>
          </Grid>

          <Alert severity="info" sx={{ mb: 2 }}>
            Salary is pro-rated from the attendance register. Where no attendance has
            been marked for the month, the full salary is shown rather than zero.
          </Alert>

          <SectionCard title={`Salary slips - ${MONTHS[month - 1]} ${year}`}>
            <Box sx={{ overflowX: 'auto' }}>
              <Table size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Employee</TableCell>
                    <TableCell align="right">Base</TableCell>
                    <TableCell align="center">P</TableCell>
                    <TableCell align="center">H</TableCell>
                    <TableCell align="center">A</TableCell>
                    <TableCell align="center">L</TableCell>
                    <TableCell align="right">Earned</TableCell>
                    <TableCell align="right">Commission</TableCell>
                    <TableCell align="right">Incentive</TableCell>
                    <TableCell align="right">Advance</TableCell>
                    <TableCell align="right">Net payable</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {slips.map((s) => (
                    <TableRow key={s.employeeId}>
                      <TableCell>
                        <Stack>
                          <Typography variant="body2" fontWeight={600}>
                            {s.employeeName}
                          </Typography>
                          <Typography variant="caption" color="text.secondary">
                            {s.employeeCode}
                          </Typography>
                        </Stack>
                      </TableCell>
                      <TableCell align="right">{money(s.baseSalary)}</TableCell>
                      <TableCell align="center">{s.daysPresent}</TableCell>
                      <TableCell align="center">{s.daysHalf}</TableCell>
                      <TableCell align="center">{s.daysAbsent}</TableCell>
                      <TableCell align="center">{s.daysLeave}</TableCell>
                      <TableCell align="right">{money(s.earnedSalary)}</TableCell>
                      <TableCell align="right">{money(s.commission)}</TableCell>
                      <TableCell align="right">{money(s.incentive)}</TableCell>
                      <TableCell align="right">
                        {Number(s.advanceDeducted) > 0 ? (
                          <Typography variant="body2" color="error.main">
                            - {money(s.advanceDeducted)}
                          </Typography>
                        ) : money(0)}
                      </TableCell>
                      <TableCell align="right">
                        <Typography variant="body2" fontWeight={700}>
                          {money(s.netPayable)}
                        </Typography>
                      </TableCell>
                    </TableRow>
                  ))}
                  {slips.length > 0 && (
                    <TableRow>
                      <TableCell colSpan={10} align="right">
                        <Typography variant="body2" fontWeight={700}>Total payroll</Typography>
                      </TableCell>
                      <TableCell align="right">
                        <Typography variant="body2" fontWeight={700} color="primary.main">
                          {money(payroll)}
                        </Typography>
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
            </Box>
            <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
              P present, H half day, A absent, L approved leave.
            </Typography>
          </SectionCard>
        </Box>
      )}

      {tab === 2 && (
        <SectionCard title="Leave requests">
          {leaves.length === 0 ? (
            <Typography variant="body2" color="text.disabled">
              No leave has been requested.
            </Typography>
          ) : (
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Employee</TableCell>
                  <TableCell>From</TableCell>
                  <TableCell>To</TableCell>
                  <TableCell>Reason</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell align="right">Decision</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {leaves.map((l) => (
                  <TableRow key={l.id}>
                    <TableCell>{employeeName(l.employeeId)}</TableCell>
                    <TableCell>{formatDate(l.fromDate)}</TableCell>
                    <TableCell>{formatDate(l.toDate)}</TableCell>
                    <TableCell>{l.reason ?? '-'}</TableCell>
                    <TableCell><StatusChip status={l.status} /></TableCell>
                    <TableCell align="right">
                      {l.status === 'PENDING' ? (
                        <Stack direction="row" spacing={0.5} justifyContent="flex-end">
                          <Button size="small" color="success"
                                  onClick={() => decideLeave(l.id, 'APPROVED')}>
                            Approve
                          </Button>
                          <Button size="small" color="error"
                                  onClick={() => decideLeave(l.id, 'REJECTED')}>
                            Reject
                          </Button>
                        </Stack>
                      ) : (
                        <Chip label={`${l.status.toLowerCase()} by ${l.decidedBy ?? '-'}`}
                              size="small" sx={{ height: 20, fontSize: '0.62rem' }} />
                      )}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </SectionCard>
      )}

      <FormDialog
        open={dialogOpen}
        title={editing ? `Edit ${editing.name}` : 'New employee'}
        onClose={() => setDialogOpen(false)}
        onSubmit={save}
        busy={busy}
        submitDisabled={!form.name.trim()}
      >
        {formError && <Alert severity="error">{formError}</Alert>}
        <TextField
          label="Full name" value={form.name} required autoFocus fullWidth
          onChange={(e) => setForm({ ...form, name: e.target.value })}
        />
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Employee code" value={form.employeeCode} fullWidth
            onChange={(e) => setForm({ ...form, employeeCode: e.target.value.toUpperCase() })}
            disabled={Boolean(editing)}
            helperText={editing ? ' ' : 'Leave blank to generate one.'}
          />
          <TextField
            label="Phone" value={form.phone} fullWidth
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
          />
        </Stack>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Designation" value={form.designation} fullWidth select
            onChange={(e) => setForm({ ...form, designation: e.target.value })}
          >
            <MenuItem value="">Not recorded</MenuItem>
            {designations.map((d) => <MenuItem key={d} value={d}>{d}</MenuItem>)}
          </TextField>
          <TextField
            label="Joined on" type="date" value={form.joinDate} fullWidth
            onChange={(e) => setForm({ ...form, joinDate: e.target.value })}
            slotProps={{ inputLabel: { shrink: true } }}
          />
        </Stack>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Monthly salary" value={form.monthlySalary} type="number" fullWidth
            onChange={(e) => setForm({ ...form, monthlySalary: e.target.value })}
          />
          <TextField
            label="Commission %" value={form.commissionPercent} type="number" fullWidth
            onChange={(e) => setForm({ ...form, commissionPercent: e.target.value })}
            helperText="Reference figure; per-job commission is set on the job card."
          />
        </Stack>
        <TextField
          label="Address" value={form.address} fullWidth multiline minRows={2}
          onChange={(e) => setForm({ ...form, address: e.target.value })}
        />
        <TextField
          label="Notes" value={form.notes} fullWidth multiline minRows={2}
          onChange={(e) => setForm({ ...form, notes: e.target.value })}
        />
      </FormDialog>

      <FormDialog
        open={moneyOpen}
        title={moneyEmployee
          ? `${moneyKind === 'advance' ? 'Salary advance' : 'Incentive'} for ${moneyEmployee.name}`
          : ''}
        onClose={() => setMoneyOpen(false)}
        onSubmit={saveMoney}
        busy={busy}
        maxWidth="xs"
        submitLabel="Record"
        submitDisabled={!(Number(moneyAmount) > 0)}
      >
        {moneyError && <Alert severity="error">{moneyError}</Alert>}
        <Alert severity="info">
          {moneyKind === 'advance'
            ? 'An advance is deducted from the next salary run until it is settled.'
            : 'An incentive is added to this month\\'s salary.'}
        </Alert>
        <TextField
          label="Amount" value={moneyAmount} type="number" required autoFocus fullWidth
          onChange={(e) => setMoneyAmount(e.target.value)}
        />
        <TextField
          label="Date" type="date" value={moneyDate} fullWidth
          onChange={(e) => setMoneyDate(e.target.value)}
          slotProps={{ inputLabel: { shrink: true } }}
        />
        <TextField
          label={moneyKind === 'advance' ? 'Note' : 'Reason'} value={moneyNote} fullWidth
          onChange={(e) => setMoneyNote(e.target.value)}
        />
      </FormDialog>
    </Box>
  )
}
'''

FILES["src/pages/AttendancePage.tsx"] = '''import {
  Alert, Box, Button, Grid, MenuItem, Stack, Table, TableBody, TableCell, TableHead,
  TableRow, TextField, Typography,
} from '@mui/material'
import { useState } from 'react'
import { api, errorMessage } from '../api/client'
import type { Attendance, AttendanceStatus, Employee } from '../api/types'
import { useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { SectionCard } from '../components/SectionCard'
import { StatCard } from '../components/StatCard'
import { StatusChip } from '../components/StatusChip'
import { FormDialog } from '../components/FormDialog'
import { ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { formatDate, isoToday } from '../util/format'

const STATUSES: AttendanceStatus[] = ['PRESENT', 'HALF_DAY', 'ABSENT', 'LEAVE', 'HOLIDAY']

export function AttendancePage() {
  const [date, setDate] = useState(isoToday())
  const [leaveOpen, setLeaveOpen] = useState(false)
  const [leaveEmployee, setLeaveEmployee] = useState<number | null>(null)
  const [leaveFrom, setLeaveFrom] = useState(isoToday())
  const [leaveTo, setLeaveTo] = useState(isoToday())
  const [leaveReason, setLeaveReason] = useState('')
  const [leaveError, setLeaveError] = useState('')
  const [busy, setBusy] = useState(false)

  const { items: employees, loading, error } = useApiList<Employee>('/employees')
  const { items: marked, reload } = useApiList<Attendance>('/attendance', { date })
  const toast = useToast()

  const statusFor = (employeeId: number) =>
    marked.find((a) => a.employeeId === employeeId)

  const mark = async (employeeId: number, status: AttendanceStatus) => {
    try {
      await api.post('/attendance', { employeeId, attendanceDate: date, status })
      reload()
    } catch (e) {
      toast.error(errorMessage(e))
    }
  }

  const markAll = async (status: AttendanceStatus) => {
    setBusy(true)
    try {
      for (const e of employees) {
        await api.post('/attendance', { employeeId: e.id, attendanceDate: date, status })
      }
      toast.success(`Everyone marked ${status.toLowerCase().replace('_', ' ')}.`)
      reload()
    } catch (e) {
      toast.error(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const requestLeave = async () => {
    setLeaveError('')
    setBusy(true)
    try {
      await api.post('/leaves', {
        employeeId: leaveEmployee,
        fromDate: leaveFrom,
        toDate: leaveTo,
        reason: leaveReason || null,
      })
      toast.success('Leave request recorded. An administrator can approve it under Team.')
      setLeaveOpen(false)
      setLeaveReason('')
    } catch (e) {
      setLeaveError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  if (error) return <ErrorState message={error} />

  const counts = STATUSES.map((s) => ({
    status: s,
    count: marked.filter((a) => a.status === s).length,
  }))
  const unmarked = employees.length - marked.length

  return (
    <Box>
      <PageHeader
        title="Attendance"
        subtitle={`Register for ${formatDate(date)}`}
        actions={
          <>
            <TextField
              type="date" size="small" value={date} sx={{ width: 160 }}
              onChange={(e) => setDate(e.target.value)}
              slotProps={{ inputLabel: { shrink: true }, htmlInput: { max: isoToday() } }}
            />
            <Button variant="outlined" onClick={() => setLeaveOpen(true)}>
              Request leave
            </Button>
            <Button variant="contained" disabled={busy || employees.length === 0}
                    onClick={() => markAll('PRESENT')}>
              Mark all present
            </Button>
          </>
        }
      />

      {employees.length === 0 ? (
        <Alert severity="info">
          No employees have been added yet. Add your staff under Team first.
        </Alert>
      ) : (
        <>
          <Grid container spacing={2} sx={{ mb: 3 }}>
            {counts.map((c) => (
              <Grid key={c.status} size={{ xs: 6, sm: 4, md: 2 }}>
                <StatCard
                  label={c.status.replace('_', ' ')}
                  value={c.count}
                  tone={c.status === 'PRESENT' ? 'success'
                    : c.status === 'ABSENT' ? 'error'
                    : c.status === 'HALF_DAY' ? 'warning' : 'default'}
                />
              </Grid>
            ))}
            <Grid size={{ xs: 6, sm: 4, md: 2 }}>
              <StatCard label="Not marked" value={unmarked}
                        tone={unmarked > 0 ? 'warning' : 'default'} />
            </Grid>
          </Grid>

          <SectionCard
            title="Register"
            subtitle="Tap a status for each person. Re-tapping corrects a mistake."
          >
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Employee</TableCell>
                  <TableCell>Current</TableCell>
                  <TableCell align="right">Mark as</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {employees.map((e) => {
                  const current = statusFor(e.id)
                  return (
                    <TableRow key={e.id}>
                      <TableCell>
                        <Stack>
                          <Typography variant="body2" fontWeight={600}>{e.name}</Typography>
                          <Typography variant="caption" color="text.secondary">
                            {e.employeeCode}{e.designation ? ` - ${e.designation}` : ''}
                          </Typography>
                        </Stack>
                      </TableCell>
                      <TableCell>
                        {current
                          ? <StatusChip status={current.status} />
                          : <Typography variant="caption" color="text.disabled">
                              Not marked
                            </Typography>}
                      </TableCell>
                      <TableCell align="right">
                        <Stack direction="row" spacing={0.5} justifyContent="flex-end"
                               flexWrap="wrap" useFlexGap>
                          {STATUSES.map((s) => (
                            <Button
                              key={s} size="small"
                              variant={current?.status === s ? 'contained' : 'outlined'}
                              color={s === 'PRESENT' ? 'success'
                                : s === 'ABSENT' ? 'error'
                                : s === 'HALF_DAY' ? 'warning' : 'inherit'}
                              onClick={() => mark(e.id, s)}
                              sx={{ minWidth: 0, px: 1, fontSize: '0.7rem' }}
                            >
                              {s === 'HALF_DAY' ? 'Half' : s.charAt(0) + s.slice(1).toLowerCase()}
                            </Button>
                          ))}
                        </Stack>
                      </TableCell>
                    </TableRow>
                  )
                })}
              </TableBody>
            </Table>
          </SectionCard>
        </>
      )}

      <FormDialog
        open={leaveOpen}
        title="Request leave"
        onClose={() => setLeaveOpen(false)}
        onSubmit={requestLeave}
        busy={busy}
        maxWidth="xs"
        submitLabel="Submit request"
        submitDisabled={!leaveEmployee}
      >
        {leaveError && <Alert severity="error">{leaveError}</Alert>}
        <TextField
          select label="Employee" value={leaveEmployee ?? ''} fullWidth required autoFocus
          onChange={(e) => setLeaveEmployee(Number(e.target.value))}
        >
          {employees.map((e) => (
            <MenuItem key={e.id} value={e.id}>{e.name}</MenuItem>
          ))}
        </TextField>
        <TextField
          label="From" type="date" value={leaveFrom} fullWidth
          onChange={(e) => setLeaveFrom(e.target.value)}
          slotProps={{ inputLabel: { shrink: true } }}
        />
        <TextField
          label="To" type="date" value={leaveTo} fullWidth
          onChange={(e) => setLeaveTo(e.target.value)}
          slotProps={{ inputLabel: { shrink: true } }}
        />
        <TextField
          label="Reason" value={leaveReason} fullWidth multiline minRows={2}
          onChange={(e) => setLeaveReason(e.target.value)}
        />
      </FormDialog>
    </Box>
  )
}
'''

FILES["src/pages/ExpensesPage.tsx"] = '''import {
  Alert, Box, Button, Grid, IconButton, MenuItem, Stack, TextField, Tooltip, Typography,
} from '@mui/material'
import AddIcon from '@mui/icons-material/Add'
import EditIcon from '@mui/icons-material/EditOutlined'
import DeleteIcon from '@mui/icons-material/DeleteOutline'
import DownloadIcon from '@mui/icons-material/FileDownloadOutlined'
import { useState } from 'react'
import { api, errorMessage, openDocument } from '../api/client'
import type { Employee, Expense, ExpenseCategoryCode, PaymentMode } from '../api/types'
import { useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { DataTable, type Column } from '../components/DataTable'
import { FormDialog } from '../components/FormDialog'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { StatCard } from '../components/StatCard'
import { ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { formatDate, isoMonthStart, isoToday, money, prettyEnum } from '../util/format'

interface CategoryTotal {
  category: ExpenseCategoryCode
  label: string
  total: number
}

const BLANK = {
  category: 'OTHER' as ExpenseCategoryCode,
  expenseDate: isoToday(),
  amount: '',
  description: '',
  paidTo: '',
  paymentMode: 'CASH' as PaymentMode,
  referenceNo: '',
  employeeId: null as number | null,
}

export function ExpensesPage() {
  const [from, setFrom] = useState(isoMonthStart())
  const [to, setTo] = useState(isoToday())
  const [dialogOpen, setDialogOpen] = useState(false)
  const [editing, setEditing] = useState<Expense | null>(null)
  const [form, setForm] = useState({ ...BLANK })
  const [formError, setFormError] = useState('')
  const [busy, setBusy] = useState(false)
  const [deleting, setDeleting] = useState<Expense | null>(null)

  const { items, loading, error, reload } = useApiList<Expense>('/expenses', { from, to })
  const { items: categories } = useApiList<CategoryTotal>('/expenses/categories')
  const { items: employees } = useApiList<Employee>('/employees')
  const { items: modes } = useApiList<{ value: PaymentMode; label: string }>('/payments/modes')
  const toast = useToast()

  const total = items.reduce((s, e) => s + Number(e.amount), 0)
  const byCategory = categories.map((c) => ({
    ...c,
    total: items.filter((e) => e.category === c.category)
      .reduce((s, e) => s + Number(e.amount), 0),
  })).filter((c) => c.total > 0).sort((a, b) => b.total - a.total)

  const openCreate = () => {
    setEditing(null)
    setForm({ ...BLANK, expenseDate: isoToday() })
    setFormError('')
    setDialogOpen(true)
  }

  const openEdit = (e: Expense) => {
    setEditing(e)
    setForm({
      category: e.category, expenseDate: e.expenseDate, amount: String(e.amount),
      description: e.description ?? '', paidTo: e.paidTo ?? '',
      paymentMode: e.paymentMode ?? 'CASH', referenceNo: e.referenceNo ?? '',
      employeeId: e.employeeId ?? null,
    })
    setFormError('')
    setDialogOpen(true)
  }

  const save = async () => {
    setFormError('')
    setBusy(true)
    const payload = { ...form, amount: Number(form.amount || 0) }
    try {
      if (editing) {
        await api.put(`/expenses/${editing.id}`, payload)
        toast.success('Expense updated.')
      } else {
        await api.post('/expenses', payload)
        toast.success('Expense recorded.')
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
      await api.delete(`/expenses/${deleting.id}`)
      toast.success('Expense removed.')
      setDeleting(null)
      reload()
    } catch (e) {
      toast.error(errorMessage(e))
      setDeleting(null)
    } finally {
      setBusy(false)
    }
  }

  const columns: Column<Expense>[] = [
    { key: 'date', label: 'Date', value: (e) => e.expenseDate,
      render: (e) => formatDate(e.expenseDate) },
    { key: 'category', label: 'Category', value: (e) => e.category,
      render: (e) => categories.find((c) => c.category === e.category)?.label
        ?? prettyEnum(e.category) },
    { key: 'description', label: 'Description', value: (e) => e.description ?? '',
      render: (e) => (
        <Typography variant="body2" noWrap sx={{ maxWidth: 320 }}>
          {e.description ?? '-'}
        </Typography>
      ) },
    { key: 'paidTo', label: 'Paid to', value: (e) => e.paidTo ?? '', hideBelow: 'md',
      render: (e) => e.paidTo ?? '-' },
    { key: 'mode', label: 'Mode', value: (e) => e.paymentMode ?? '', hideBelow: 'lg',
      render: (e) => prettyEnum(e.paymentMode) },
    { key: 'amount', label: 'Amount', align: 'right', value: (e) => Number(e.amount),
      render: (e) => (
        <Typography variant="body2" fontWeight={700}>{money(e.amount)}</Typography>
      ) },
    { key: 'actions', label: '', align: 'right', sortable: false, width: 90,
      render: (e) => (
        <Stack direction="row" spacing={0.5} justifyContent="flex-end">
          <Tooltip title="Edit">
            <IconButton size="small" onClick={() => openEdit(e)}>
              <EditIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="Remove">
            <IconButton size="small" color="error" onClick={() => setDeleting(e)}>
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
        title="Expenses"
        subtitle="Rent, power, salaries and everything else the shop costs to run"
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
            <Tooltip title="Export this period to CSV">
              <IconButton
                onClick={() => openDocument(`/reports/expenses/csv?from=${from}&to=${to}`,
                  `expenses-${from}-to-${to}.csv`)
                  .catch((e) => toast.error(errorMessage(e)))}
              >
                <DownloadIcon />
              </IconButton>
            </Tooltip>
            <Button variant="contained" startIcon={<AddIcon />} onClick={openCreate}>
              Record expense
            </Button>
          </>
        }
      />

      <Grid container spacing={2} sx={{ mb: 3 }}>
        <Grid size={{ xs: 12, sm: 6, md: 3 }}>
          <StatCard
            label="Total for the period" value={money(total)} tone="error"
            hint={`${items.length} entry(ies)`}
          />
        </Grid>
        {byCategory.slice(0, 3).map((c) => (
          <Grid key={c.category} size={{ xs: 12, sm: 6, md: 3 }}>
            <StatCard label={c.label} value={money(c.total)} />
          </Grid>
        ))}
      </Grid>

      <DataTable
        columns={columns} rows={items} loading={loading}
        getRowKey={(e) => e.id}
        initialSort={{ key: 'date', direction: 'desc' }}
        emptyTitle="No expenses in this period"
        emptyDescription="Record what the shop spends so the profit figure means something."
        emptyAction={<Button variant="contained" onClick={openCreate}>Record an expense</Button>}
      />

      <FormDialog
        open={dialogOpen}
        title={editing ? 'Edit expense' : 'Record an expense'}
        onClose={() => setDialogOpen(false)}
        onSubmit={save}
        busy={busy}
        submitDisabled={!(Number(form.amount) > 0)}
      >
        {formError && <Alert severity="error">{formError}</Alert>}
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            select label="Category" value={form.category} fullWidth required autoFocus
            onChange={(e) =>
              setForm({ ...form, category: e.target.value as ExpenseCategoryCode })}
          >
            {categories.map((c) => (
              <MenuItem key={c.category} value={c.category}>{c.label}</MenuItem>
            ))}
          </TextField>
          <TextField
            label="Amount" value={form.amount} type="number" fullWidth required
            onChange={(e) => setForm({ ...form, amount: e.target.value })}
          />
        </Stack>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Date" type="date" value={form.expenseDate} fullWidth
            onChange={(e) => setForm({ ...form, expenseDate: e.target.value })}
            slotProps={{ inputLabel: { shrink: true }, htmlInput: { max: isoToday() } }}
          />
          <TextField
            select label="Paid by" value={form.paymentMode} fullWidth
            onChange={(e) => setForm({ ...form, paymentMode: e.target.value as PaymentMode })}
          >
            {modes.map((m) => <MenuItem key={m.value} value={m.value}>{m.label}</MenuItem>)}
          </TextField>
        </Stack>
        <TextField
          label="Description" value={form.description} fullWidth multiline minRows={2}
          onChange={(e) => setForm({ ...form, description: e.target.value })}
        />
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Paid to" value={form.paidTo} fullWidth
            onChange={(e) => setForm({ ...form, paidTo: e.target.value })}
          />
          <TextField
            label="Reference" value={form.referenceNo} fullWidth
            onChange={(e) => setForm({ ...form, referenceNo: e.target.value })}
          />
        </Stack>
        {form.category === 'SALARIES' && (
          <TextField
            select label="Employee (optional)" value={form.employeeId ?? ''} fullWidth
            onChange={(e) => setForm({
              ...form, employeeId: e.target.value ? Number(e.target.value) : null,
            })}
          >
            <MenuItem value="">Not specific to one person</MenuItem>
            {employees.map((emp) => (
              <MenuItem key={emp.id} value={emp.id}>{emp.name}</MenuItem>
            ))}
          </TextField>
        )}
      </FormDialog>

      <ConfirmDialog
        open={Boolean(deleting)}
        title="Remove this expense?"
        message={deleting
          ? `${money(deleting.amount)} on ${formatDate(deleting.expenseDate)} will be deleted. This changes your profit figures.`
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
