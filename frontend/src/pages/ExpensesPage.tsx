import {
  Alert, Box, Button, IconButton, MenuItem, Stack, TextField, Tooltip, Typography,
} from '@mui/material'
import Grid from '@mui/material/Grid2'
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
