import {
  Alert, Autocomplete, Box, Button, Divider, FormControlLabel, IconButton, Stack, Switch, TextField, Typography,
} from '@mui/material'
import Grid from '@mui/material/Grid2'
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
