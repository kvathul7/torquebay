import {
  Alert, Box, Button, Chip, IconButton, MenuItem, Stack, Tab, Tabs, Table, TableBody, TableCell, TableHead, TableRow, TextField, Tooltip, Typography,
} from '@mui/material'
import Grid from '@mui/material/Grid2'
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
            : 'An incentive is added to this month\'s salary.'}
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
