import {
  Autocomplete, Box, Button, Card, CardContent, Chip, Divider, IconButton, LinearProgress, MenuItem, Stack, TextField, ToggleButton, ToggleButtonGroup, Tooltip, Typography,
} from '@mui/material'
import Grid from '@mui/material/Grid2'
import AddIcon from '@mui/icons-material/Add'
import DeleteIcon from '@mui/icons-material/DeleteOutline'
import ViewListIcon from '@mui/icons-material/ViewList'
import ViewKanbanIcon from '@mui/icons-material/ViewKanbanOutlined'
import PrintIcon from '@mui/icons-material/PrintOutlined'
import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, errorMessage, openDocument } from '../api/client'
import type {
  Customer, Employee, JobCardSummary, JobStatus, ServiceCatalogItem, Vehicle,
} from '../api/types'
import { useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { DataTable, type Column } from '../components/DataTable'
import { SearchField } from '../components/SearchField'
import { FormDialog } from '../components/FormDialog'
import { StatusChip } from '../components/StatusChip'
import { EmptyState, ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { useAuth } from '../auth/AuthContext'
import { formatDate, isoToday, money } from '../util/format'

const BOARD_COLUMNS: JobStatus[] = [
  'BOOKED', 'VEHICLE_RECEIVED', 'IN_PROGRESS', 'WAITING_FOR_PARTS',
  'QUALITY_CHECK', 'READY_FOR_DELIVERY',
]

interface ServiceLineDraft {
  serviceId: number | null
  description: string
  quantity: string
  unitPrice: string
}

export function JobCardsPage() {
  const [query, setQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState<JobStatus | ''>('')
  const [view, setView] = useState<'list' | 'board'>('list')
  const [dialogOpen, setDialogOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [formError, setFormError] = useState('')

  const [customerId, setCustomerId] = useState<number | null>(null)
  const [vehicleId, setVehicleId] = useState<number | null>(null)
  const [description, setDescription] = useState('')
  const [promisedDate, setPromisedDate] = useState('')
  const [odometer, setOdometer] = useState('')
  const [estimateOverride, setEstimateOverride] = useState('')
  const [lines, setLines] = useState<ServiceLineDraft[]>([])
  const [assignedIds, setAssignedIds] = useState<number[]>([])
  const [commission, setCommission] = useState('')

  const { items, loading, error, reload } = useApiList<JobCardSummary>('/job-cards',
    { ...(query.trim() ? { q: query.trim() } : {}), ...(statusFilter ? { status: statusFilter } : {}) })
  const { items: customers } = useApiList<Customer>('/customers')
  const { items: vehicles } = useApiList<Vehicle>('/vehicles',
    customerId ? { customerId } : undefined, Boolean(customerId))
  const { items: services } = useApiList<ServiceCatalogItem>('/services')
  const { can } = useAuth()
  const { items: employees } = useApiList<Employee>('/employees', undefined, can('manageJobCards'))
  const { items: statuses } =
    useApiList<{ value: JobStatus; label: string }>('/job-cards/statuses')

  const toast = useToast()
  const navigate = useNavigate()

  const estimatedFromLines = useMemo(
    () => lines.reduce((sum, l) =>
      sum + (Number(l.quantity || 1) * Number(l.unitPrice || 0)), 0),
    [lines],
  )

  const resetForm = () => {
    setCustomerId(null); setVehicleId(null); setDescription(''); setPromisedDate('')
    setOdometer(''); setEstimateOverride(''); setLines([]); setAssignedIds([])
    setCommission(''); setFormError('')
  }

  const addLine = (service?: ServiceCatalogItem) => {
    setLines((current) => [...current, {
      serviceId: service?.id ?? null,
      description: service?.name ?? '',
      quantity: '1',
      unitPrice: service ? String(service.defaultPrice) : '',
    }])
  }

  const updateLine = (index: number, patch: Partial<ServiceLineDraft>) =>
    setLines((current) => current.map((l, i) => (i === index ? { ...l, ...patch } : l)))

  const removeLine = (index: number) =>
    setLines((current) => current.filter((_, i) => i !== index))

  const save = async () => {
    setFormError('')
    setBusy(true)
    try {
      const { data } = await api.post('/job-cards', {
        customerId,
        vehicleId,
        description: description.trim() || null,
        promisedDate: promisedDate || null,
        odometerReading: odometer ? Number(odometer) : null,
        estimatedPrice: estimateOverride ? Number(estimateOverride) : null,
        services: lines
          .filter((l) => l.description.trim() || l.serviceId)
          .map((l) => ({
            serviceId: l.serviceId,
            description: l.description.trim() || null,
            quantity: Number(l.quantity || 1),
            unitPrice: l.unitPrice === '' ? null : Number(l.unitPrice),
          })),
        assignments: assignedIds.map((employeeId) => ({
          employeeId,
          roleInJob: 'Technician',
          commissionAmount: commission ? Number(commission) / assignedIds.length : 0,
        })),
      })
      toast.success(`Job card ${data.jobNumber} opened.`)
      setDialogOpen(false)
      resetForm()
      navigate(`/job-cards/${data.id}`)
    } catch (e) {
      setFormError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const columns: Column<JobCardSummary>[] = [
    { key: 'job', label: 'Job', value: (j) => j.jobCard.jobNumber,
      render: (j) => (
        <Stack>
          <Typography variant="body2" fontWeight={700}>{j.jobCard.jobNumber}</Typography>
          <Typography variant="caption" color="text.secondary">
            {formatDate(j.jobCard.createdAt)}
          </Typography>
        </Stack>
      ) },
    { key: 'vehicle', label: 'Vehicle', value: (j) => j.registrationNo,
      render: (j) => (
        <Stack>
          <Typography variant="body2" fontWeight={600}
                      sx={{ fontFamily: 'Consolas, monospace' }}>
            {j.registrationNo}
          </Typography>
          <Typography variant="caption" color="text.secondary">
            {j.vehicleDescription}
          </Typography>
        </Stack>
      ) },
    { key: 'customer', label: 'Customer', value: (j) => j.customerName,
      render: (j) => (
        <Stack>
          <Typography variant="body2">{j.customerName}</Typography>
          <Typography variant="caption" color="text.secondary">{j.customerPhone}</Typography>
        </Stack>
      ) },
    { key: 'status', label: 'Status', value: (j) => j.jobCard.status,
      render: (j) => (
        <Stack direction="row" spacing={0.5} alignItems="center">
          <StatusChip status={j.jobCard.status} />
          {j.delayed && (
            <Chip label="Overdue" color="error" size="small"
                  sx={{ height: 20, fontSize: '0.62rem' }} />
          )}
        </Stack>
      ) },
    { key: 'progress', label: 'Progress', value: (j) => j.jobCard.progressPercent,
      hideBelow: 'md',
      render: (j) => (
        <Box sx={{ minWidth: 92 }}>
          <LinearProgress
            variant="determinate" value={j.jobCard.progressPercent}
            sx={{ mb: 0.3 }}
            color={j.delayed ? 'error' : 'primary'}
          />
          <Typography variant="caption" color="text.secondary">
            {j.jobCard.progressPercent}%
          </Typography>
        </Box>
      ) },
    { key: 'promised', label: 'Promised', value: (j) => j.jobCard.promisedDate ?? '',
      hideBelow: 'md',
      render: (j) => (
        <Typography variant="body2" color={j.delayed ? 'error.main' : 'text.primary'}>
          {formatDate(j.jobCard.promisedDate)}
        </Typography>
      ) },
    { key: 'estimate', label: 'Estimate', align: 'right',
      value: (j) => Number(j.jobCard.estimatedPrice), hideBelow: 'lg',
      render: (j) => money(j.jobCard.estimatedPrice) },
    { key: 'invoiced', label: 'Billed', value: (j) => (j.invoiced ? 1 : 0), hideBelow: 'lg',
      render: (j) => j.invoiced
        ? <Chip label="Invoiced" color="success" size="small" sx={{ height: 20 }} />
        : <Typography variant="caption" color="text.disabled">Not yet</Typography> },
    { key: 'actions', label: '', align: 'right', sortable: false, width: 56,
      render: (j) => (
        <Tooltip title="Print job card">
          <IconButton
            size="small"
            onClick={(e) => {
              e.stopPropagation()
              openDocument(`/job-cards/${j.jobCard.id}/pdf`).catch(
                (err) => toast.error(errorMessage(err)))
            }}
          >
            <PrintIcon fontSize="small" />
          </IconButton>
        </Tooltip>
      ) },
  ]

  if (error) return <ErrorState message={error} onRetry={reload} />

  const board = BOARD_COLUMNS.map((status) => ({
    status,
    label: statuses.find((s) => s.value === status)?.label ?? status,
    jobs: items.filter((j) => j.jobCard.status === status),
  }))

  return (
    <Box>
      <PageHeader
        title="Job cards"
        subtitle={can('manageJobCards')
          ? `${items.length} job card${items.length === 1 ? '' : 's'}`
          : 'Work assigned to you'}
        actions={
          <>
            <ToggleButtonGroup
              size="small" exclusive value={view}
              onChange={(_, v) => v && setView(v)}
            >
              <ToggleButton value="list"><ViewListIcon fontSize="small" /></ToggleButton>
              <ToggleButton value="board"><ViewKanbanIcon fontSize="small" /></ToggleButton>
            </ToggleButtonGroup>
            <TextField
              select size="small" value={statusFilter} sx={{ width: 180 }}
              onChange={(e) => setStatusFilter(e.target.value as JobStatus | '')}
            >
              <MenuItem value="">All statuses</MenuItem>
              {statuses.map((s) => (
                <MenuItem key={s.value} value={s.value}>{s.label}</MenuItem>
              ))}
            </TextField>
            <SearchField value={query} onChange={setQuery} placeholder="Job number or work" />
            {can('manageJobCards') && (
              <Button variant="contained" startIcon={<AddIcon />}
                      onClick={() => { resetForm(); setDialogOpen(true) }}>
                New job card
              </Button>
            )}
          </>
        }
      />

      {view === 'list' ? (
        <DataTable
          columns={columns} rows={items} loading={loading}
          getRowKey={(j) => j.jobCard.id}
          onRowClick={(j) => navigate(`/job-cards/${j.jobCard.id}`)}
          initialSort={{ key: 'job', direction: 'desc' }}
          emptyTitle={query || statusFilter ? 'No job cards matched' : 'No job cards yet'}
          emptyDescription={can('manageJobCards')
            ? 'Open a job card when a vehicle arrives, or convert an enquiry from the diary.'
            : 'Job cards assigned to you will appear here.'}
          emptyAction={can('manageJobCards') && !query && !statusFilter
            ? <Button variant="contained" onClick={() => { resetForm(); setDialogOpen(true) }}>
                Open a job card
              </Button>
            : undefined}
        />
      ) : (
        <Box sx={{ display: 'flex', gap: 2, overflowX: 'auto', pb: 2 }}>
          {board.map((col) => (
            <Box key={col.status} sx={{ minWidth: 268, width: 268, flexShrink: 0 }}>
              <Stack direction="row" justifyContent="space-between" alignItems="center"
                     sx={{ mb: 1, px: 0.5 }}>
                <Typography variant="overline" color="text.secondary">{col.label}</Typography>
                <Chip label={col.jobs.length} size="small" sx={{ height: 20 }} />
              </Stack>
              <Stack spacing={1}>
                {col.jobs.length === 0 && (
                  <Card sx={{ borderStyle: 'dashed' }}>
                    <CardContent sx={{ py: 2.5, textAlign: 'center' }}>
                      <Typography variant="caption" color="text.disabled">Empty</Typography>
                    </CardContent>
                  </Card>
                )}
                {col.jobs.map((j) => (
                  <Card
                    key={j.jobCard.id}
                    onClick={() => navigate(`/job-cards/${j.jobCard.id}`)}
                    sx={{
                      cursor: 'pointer',
                      borderLeft: '3px solid',
                      borderLeftColor: j.delayed ? 'error.main' : 'primary.main',
                      '&:hover': { borderColor: 'primary.main' },
                    }}
                  >
                    <CardContent sx={{ py: 1.5, px: 1.75, '&:last-child': { pb: 1.5 } }}>
                      <Stack direction="row" justifyContent="space-between" alignItems="center">
                        <Typography variant="caption" fontWeight={700}>
                          {j.jobCard.jobNumber}
                        </Typography>
                        {j.delayed && (
                          <Chip label="Late" color="error" size="small"
                                sx={{ height: 17, fontSize: '0.58rem' }} />
                        )}
                      </Stack>
                      <Typography variant="body2" fontWeight={600}
                                  sx={{ fontFamily: 'Consolas, monospace', mt: 0.5 }}>
                        {j.registrationNo}
                      </Typography>
                      <Typography variant="caption" color="text.secondary" noWrap display="block">
                        {j.vehicleDescription} - {j.customerName}
                      </Typography>
                      <LinearProgress
                        variant="determinate" value={j.jobCard.progressPercent}
                        sx={{ mt: 1 }} color={j.delayed ? 'error' : 'primary'}
                      />
                      <Stack direction="row" justifyContent="space-between" sx={{ mt: 0.75 }}>
                        <Typography variant="caption" color="text.disabled">
                          {formatDate(j.jobCard.promisedDate)}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          {money(j.jobCard.estimatedPrice)}
                        </Typography>
                      </Stack>
                    </CardContent>
                  </Card>
                ))}
              </Stack>
            </Box>
          ))}
        </Box>
      )}

      <FormDialog
        open={dialogOpen}
        title="Open a job card"
        onClose={() => setDialogOpen(false)}
        onSubmit={save}
        busy={busy}
        maxWidth="md"
        submitLabel="Open job card"
        submitDisabled={!customerId || !vehicleId}
      >
        {formError && <Typography color="error" variant="body2">{formError}</Typography>}

        <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
          <Autocomplete
            sx={{ flex: 1 }}
            options={customers}
            getOptionLabel={(c) => `${c.name}  -  ${c.phone}`}
            value={customers.find((c) => c.id === customerId) ?? null}
            onChange={(_, value) => { setCustomerId(value?.id ?? null); setVehicleId(null) }}
            renderInput={(params) => <TextField {...params} label="Customer" required autoFocus />}
          />
          <Autocomplete
            sx={{ flex: 1 }}
            options={vehicles}
            disabled={!customerId}
            getOptionLabel={(v) =>
              `${v.registrationNo}  -  ${[v.brand, v.model].filter(Boolean).join(' ')}`}
            value={vehicles.find((v) => v.id === vehicleId) ?? null}
            onChange={(_, value) => setVehicleId(value?.id ?? null)}
            renderInput={(params) => (
              <TextField
                {...params} label="Vehicle" required
                helperText={customerId && vehicles.length === 0
                  ? 'This customer has no vehicle registered yet.' : ' '}
              />
            )}
          />
        </Stack>

        <TextField
          label="Work requested" value={description} fullWidth multiline minRows={2}
          onChange={(e) => setDescription(e.target.value)}
          helperText="What the customer has asked for, in their words."
        />

        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Promised delivery" type="date" value={promisedDate} fullWidth
            onChange={(e) => setPromisedDate(e.target.value)}
            slotProps={{ inputLabel: { shrink: true }, htmlInput: { min: isoToday() } }}
          />
          <TextField
            label="Odometer (km)" type="number" value={odometer} fullWidth
            onChange={(e) => setOdometer(e.target.value)}
          />
        </Stack>

        <Divider textAlign="left">
          <Typography variant="overline" color="text.secondary">Services requested</Typography>
        </Divider>

        <Autocomplete
          options={services}
          groupBy={(s) => s.category ?? 'Other'}
          getOptionLabel={(s) => `${s.name}  -  ${money(s.defaultPrice)}`}
          value={null}
          blurOnSelect
          onChange={(_, value) => value && addLine(value)}
          renderInput={(params) => (
            <TextField {...params} label="Add a service from the catalogue" />
          )}
        />

        {lines.length === 0 ? (
          <EmptyState
            title="No services added"
            description="Pick from the catalogue above, or add a custom line."
            action={<Button size="small" onClick={() => addLine()}>Add a custom line</Button>}
          />
        ) : (
          <Stack spacing={1}>
            {lines.map((line, index) => (
              <Stack key={index} direction="row" spacing={1} alignItems="flex-start">
                <TextField
                  label="Description" value={line.description} sx={{ flex: 1 }}
                  onChange={(e) => updateLine(index, { description: e.target.value })}
                />
                <TextField
                  label="Qty" value={line.quantity} type="number" sx={{ width: 84 }}
                  onChange={(e) => updateLine(index, { quantity: e.target.value })}
                />
                <TextField
                  label="Rate" value={line.unitPrice} type="number" sx={{ width: 118 }}
                  onChange={(e) => updateLine(index, { unitPrice: e.target.value })}
                />
                <Box sx={{ width: 108, pt: 1 }}>
                  <Typography variant="body2" align="right" fontWeight={600}>
                    {money(Number(line.quantity || 1) * Number(line.unitPrice || 0))}
                  </Typography>
                </Box>
                <IconButton onClick={() => removeLine(index)} sx={{ mt: 0.25 }}>
                  <DeleteIcon fontSize="small" />
                </IconButton>
              </Stack>
            ))}
            <Button size="small" onClick={() => addLine()} sx={{ alignSelf: 'flex-start' }}>
              Add another line
            </Button>
          </Stack>
        )}

        <Divider />

        <Grid container spacing={2}>
          <Grid size={{ xs: 12, sm: 6 }}>
            <TextField
              label="Estimate override" value={estimateOverride} type="number" fullWidth
              onChange={(e) => setEstimateOverride(e.target.value)}
              helperText={`Leave blank to use the line total, ${money(estimatedFromLines)}.`}
            />
          </Grid>
          {can('manageJobCards') && employees.length > 0 && (
            <Grid size={{ xs: 12, sm: 6 }}>
              <Autocomplete
                multiple
                options={employees}
                getOptionLabel={(e) => `${e.name} (${e.employeeCode})`}
                value={employees.filter((e) => assignedIds.includes(e.id))}
                onChange={(_, value) => setAssignedIds(value.map((v) => v.id))}
                renderInput={(params) => (
                  <TextField {...params} label="Assign to"
                             helperText="Who is doing the work." />
                )}
              />
            </Grid>
          )}
          {assignedIds.length > 0 && (
            <Grid size={{ xs: 12, sm: 6 }}>
              <TextField
                label="Total commission for this job" value={commission} type="number" fullWidth
                onChange={(e) => setCommission(e.target.value)}
                helperText={`Split equally between ${assignedIds.length} assignee(s).`}
              />
            </Grid>
          )}
        </Grid>
      </FormDialog>
    </Box>
  )
}
