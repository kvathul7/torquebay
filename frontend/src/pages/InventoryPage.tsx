import {
  Alert, Autocomplete, Box, Button, Chip, IconButton, MenuItem, Stack, Tab, Tabs, TextField, Tooltip, Typography,
} from '@mui/material'
import Grid from '@mui/material/Grid2'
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
