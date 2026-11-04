"""Generates the job card list, job card detail and bookings pages."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent / "frontend"

FILES = {}

FILES["src/pages/JobCardsPage.tsx"] = '''import {
  Autocomplete, Box, Button, Card, CardContent, Chip, Divider, Grid, IconButton,
  LinearProgress, MenuItem, Stack, TextField, ToggleButton, ToggleButtonGroup,
  Tooltip, Typography,
} from '@mui/material'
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
'''

FILES["src/pages/JobCardDetailPage.tsx"] = '''import {
  Alert, Autocomplete, Box, Button, Card, CardMedia, Chip, Divider, Grid, IconButton,
  LinearProgress, MenuItem, Slider, Stack, Table, TableBody, TableCell, TableHead,
  TableRow, TextField, Tooltip, Typography,
} from '@mui/material'
import ArrowBackIcon from '@mui/icons-material/ArrowBack'
import PrintIcon from '@mui/icons-material/PrintOutlined'
import ReceiptIcon from '@mui/icons-material/ReceiptLongOutlined'
import AddPhotoIcon from '@mui/icons-material/AddAPhotoOutlined'
import DeleteIcon from '@mui/icons-material/DeleteOutline'
import CheckCircleIcon from '@mui/icons-material/CheckCircleOutline'
import CampaignIcon from '@mui/icons-material/CampaignOutlined'
import { useRef, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { api, errorMessage, openDocument } from '../api/client'
import type { JobCardDetail, JobStatus, PhotoType, Product } from '../api/types'
import { useApiData, useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { SectionCard } from '../components/SectionCard'
import { LabelValue } from '../components/LabelValue'
import { StatusChip } from '../components/StatusChip'
import { FormDialog } from '../components/FormDialog'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { EmptyState, ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { useAuth } from '../auth/AuthContext'
import { formatDate, formatDateTime, money, prettyEnum, quantity } from '../util/format'

const PHOTO_TYPES: PhotoType[] = ['BEFORE', 'AFTER', 'PROGRESS', 'DOCUMENT']

export function JobCardDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const toast = useToast()
  const { can } = useAuth()

  const { data, loading, error, reload } = useApiData<JobCardDetail>(`/job-cards/${id}`)
  const { items: products } = useApiList<Product>('/inventory/products', undefined,
    can('consumeStock'))

  const [statusTarget, setStatusTarget] = useState<JobStatus | ''>('')
  const [statusNote, setStatusNote] = useState('')
  const [busy, setBusy] = useState(false)
  const [progress, setProgress] = useState<number | null>(null)

  const [approvalOpen, setApprovalOpen] = useState(false)
  const [approvalNote, setApprovalNote] = useState('')

  const [partOpen, setPartOpen] = useState(false)
  const [partId, setPartId] = useState<number | null>(null)
  const [partQty, setPartQty] = useState('1')
  const [partNote, setPartNote] = useState('')
  const [partError, setPartError] = useState('')

  const [photoType, setPhotoType] = useState<PhotoType>('BEFORE')
  const [photoCaption, setPhotoCaption] = useState('')
  const [uploading, setUploading] = useState(false)
  const [deletePhotoId, setDeletePhotoId] = useState<number | null>(null)
  const fileInput = useRef<HTMLInputElement>(null)

  if (loading) return <LinearProgress />
  if (error) return <ErrorState message={error} onRetry={reload} />
  if (!data) return null

  const job = data.jobCard
  const terminal = job.status === 'DELIVERED' || job.status === 'CANCELLED'

  const changeStatus = async (target: JobStatus) => {
    setBusy(true)
    try {
      await api.post(`/job-cards/${job.id}/status`, { status: target, note: statusNote || null })
      toast.success(`Moved to ${prettyEnum(target)}.`)
      setStatusTarget('')
      setStatusNote('')
      reload()
    } catch (e) {
      toast.error(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const saveProgress = async (value: number) => {
    try {
      await api.post(`/job-cards/${job.id}/progress`, { progressPercent: value })
      reload()
    } catch (e) {
      toast.error(errorMessage(e))
    }
  }

  const recordApproval = async () => {
    setBusy(true)
    try {
      await api.post(`/job-cards/${job.id}/approval`,
        { approved: true, note: approvalNote || null })
      toast.success('Customer approval recorded.')
      setApprovalOpen(false)
      setApprovalNote('')
      reload()
    } catch (e) {
      toast.error(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const issuePart = async () => {
    setPartError('')
    setBusy(true)
    try {
      await api.post(`/job-cards/${job.id}/consume-part`, {
        productId: partId,
        quantity: Number(partQty),
        notes: partNote || null,
      })
      toast.success('Parts issued to this job.')
      setPartOpen(false)
      setPartId(null); setPartQty('1'); setPartNote('')
      reload()
    } catch (e) {
      setPartError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const uploadPhoto = async (file: File) => {
    setUploading(true)
    const body = new FormData()
    body.append('file', file)
    try {
      await api.post(`/job-cards/${job.id}/photos`, body, {
        params: { type: photoType, caption: photoCaption || undefined },
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      toast.success(`${prettyEnum(photoType)} photo attached.`)
      setPhotoCaption('')
      reload()
    } catch (e) {
      toast.error(errorMessage(e))
    } finally {
      setUploading(false)
      if (fileInput.current) fileInput.current.value = ''
    }
  }

  const removePhoto = async () => {
    if (!deletePhotoId) return
    try {
      await api.delete(`/job-cards/photos/${deletePhotoId}`)
      toast.success('Photo removed.')
      setDeletePhotoId(null)
      reload()
    } catch (e) {
      toast.error(errorMessage(e))
      setDeletePhotoId(null)
    }
  }

  const raiseInvoice = () => {
    navigate('/invoices', {
      state: {
        prefillJobCardId: job.id,
        prefillCustomerId: job.customerId,
        prefillVehicleId: job.vehicleId,
      },
    })
  }

  return (
    <Box>
      <PageHeader
        title={job.jobNumber}
        subtitle={`${data.vehicle.registrationNo}  -  ${data.customer.name}  -  ${data.customer.phone}`}
        crumbs={[{ label: 'Job cards', to: '/job-cards' }, { label: job.jobNumber }]}
        actions={
          <>
            <Button startIcon={<ArrowBackIcon />} variant="outlined" size="small"
                    onClick={() => navigate('/job-cards')}>
              Back
            </Button>
            <Button
              startIcon={<PrintIcon />} variant="outlined" size="small"
              onClick={() => openDocument(`/job-cards/${job.id}/pdf`)
                .catch((e) => toast.error(errorMessage(e)))}
            >
              Print
            </Button>
            {can('viewReports') && (
              <Button
                startIcon={<CampaignIcon />} variant="outlined" size="small"
                onClick={() => navigate('/marketing', { state: { jobCardId: job.id } })}
              >
                Marketing
              </Button>
            )}
            {can('manageInvoices') && (
              data.invoiceId ? (
                <Button
                  startIcon={<ReceiptIcon />} variant="contained" size="small"
                  onClick={() => navigate(`/invoices/${data.invoiceId}`)}
                >
                  {data.invoiceNumber}
                </Button>
              ) : (
                <Button startIcon={<ReceiptIcon />} variant="contained" size="small"
                        onClick={raiseInvoice}>
                  Raise invoice
                </Button>
              )
            )}
          </>
        }
      />

      {job.status === 'CANCELLED' && (
        <Alert severity="error" sx={{ mb: 2 }}>This job card has been cancelled.</Alert>
      )}
      {job.status === 'DELIVERED' && (
        <Alert severity="success" sx={{ mb: 2 }}>
          Delivered {formatDateTime(job.deliveredAt)}. The record is now read-only.
        </Alert>
      )}
      {!job.customerApproved && !terminal && (
        <Alert
          severity="warning" sx={{ mb: 2 }}
          action={
            can('manageJobCards') && (
              <Button color="inherit" size="small" onClick={() => setApprovalOpen(true)}>
                Record approval
              </Button>
            )
          }
        >
          The customer has not approved this work yet. Approval is required before the
          job can be marked ready for delivery.
        </Alert>
      )}

      <Grid container spacing={2}>
        {/* ------------------------------------------------ status and progress */}
        <Grid size={{ xs: 12, lg: 4 }}>
          <SectionCard title="Status">
            <Stack spacing={2.5}>
              <Stack direction="row" spacing={1} alignItems="center">
                <StatusChip status={job.status} size="medium" />
                <Typography variant="caption" color="text.secondary">
                  {job.progressPercent}% complete
                </Typography>
              </Stack>

              <Box>
                <Typography variant="overline" color="text.secondary">Progress</Typography>
                <Slider
                  value={progress ?? job.progressPercent}
                  onChange={(_, v) => setProgress(v as number)}
                  onChangeCommitted={(_, v) => { saveProgress(v as number); setProgress(null) }}
                  disabled={terminal}
                  valueLabelDisplay="auto"
                  step={5} marks min={0} max={100}
                />
              </Box>

              {data.allowedNextStatuses.length > 0 ? (
                <Stack spacing={1.5}>
                  <TextField
                    select label="Move to" value={statusTarget} fullWidth
                    onChange={(e) => setStatusTarget(e.target.value as JobStatus)}
                  >
                    {data.allowedNextStatuses.map((s) => (
                      <MenuItem key={s} value={s}>{prettyEnum(s)}</MenuItem>
                    ))}
                  </TextField>
                  <TextField
                    label="Note (optional)" value={statusNote} fullWidth
                    onChange={(e) => setStatusNote(e.target.value)}
                  />
                  <Button
                    variant="contained" disabled={!statusTarget || busy}
                    onClick={() => statusTarget && changeStatus(statusTarget)}
                  >
                    Update status
                  </Button>
                </Stack>
              ) : (
                <Alert severity="info">
                  This job is closed, so its status can no longer change.
                </Alert>
              )}

              <Divider />
              <LabelValue label="Opened" value={formatDateTime(job.createdAt)} />
              <LabelValue label="Vehicle received" value={formatDateTime(job.receivedAt)} />
              <LabelValue label="Promised" value={formatDate(job.promisedDate)} />
              <LabelValue label="Delivered" value={formatDateTime(job.deliveredAt)} />
              <LabelValue label="Odometer"
                          value={job.odometerReading ? `${job.odometerReading} km` : '-'} />
              <LabelValue label="Opened by" value={job.createdBy ?? '-'} />
              {job.customerApproved && (
                <LabelValue
                  label="Customer approved"
                  value={`${formatDateTime(job.approvedAt)}${job.customerApprovalNote ? ` - ${job.customerApprovalNote}` : ''}`}
                />
              )}
            </Stack>
          </SectionCard>
        </Grid>

        <Grid size={{ xs: 12, lg: 8 }}>
          <Stack spacing={2}>
            {/* ---------------------------------------------- work and services */}
            <SectionCard
              title="Work requested"
              subtitle={`${data.services.length} service line(s)`}
            >
              {job.description && (
                <Typography variant="body2" sx={{ mb: 2, whiteSpace: 'pre-line' }}>
                  {job.description}
                </Typography>
              )}
              {data.services.length === 0 ? (
                <Typography variant="body2" color="text.disabled">
                  No service lines were added to this job card.
                </Typography>
              ) : (
                <Table size="small">
                  <TableHead>
                    <TableRow>
                      <TableCell>Service</TableCell>
                      <TableCell align="right">Qty</TableCell>
                      <TableCell align="right">Rate</TableCell>
                      <TableCell align="right">Amount</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {data.services.map((s) => (
                      <TableRow key={s.id}>
                        <TableCell>{s.description}</TableCell>
                        <TableCell align="right">{quantity(s.quantity)}</TableCell>
                        <TableCell align="right">{money(s.unitPrice)}</TableCell>
                        <TableCell align="right">{money(s.lineTotal)}</TableCell>
                      </TableRow>
                    ))}
                    <TableRow>
                      <TableCell colSpan={3} align="right">
                        <Typography variant="body2" fontWeight={700}>Services total</Typography>
                      </TableCell>
                      <TableCell align="right">
                        <Typography variant="body2" fontWeight={700}>
                          {money(data.servicesTotal)}
                        </Typography>
                      </TableCell>
                    </TableRow>
                    <TableRow>
                      <TableCell colSpan={3} align="right">
                        <Typography variant="body2" color="text.secondary">
                          Estimate given
                        </Typography>
                      </TableCell>
                      <TableCell align="right">
                        <Typography variant="body2" color="primary.main" fontWeight={700}>
                          {money(job.estimatedPrice)}
                        </Typography>
                      </TableCell>
                    </TableRow>
                  </TableBody>
                </Table>
              )}
            </SectionCard>

            {/* -------------------------------------------------- parts issued */}
            {can('consumeStock') && (
              <SectionCard
                title="Parts and materials used"
                subtitle={`Cost so far ${money(data.partsCost)}`}
                actions={
                  !terminal && (
                    <Button size="small" variant="outlined" onClick={() => setPartOpen(true)}>
                      Issue parts
                    </Button>
                  )
                }
              >
                {data.partsUsed.length === 0 ? (
                  <Typography variant="body2" color="text.disabled">
                    Nothing has been issued from stock to this job yet.
                  </Typography>
                ) : (
                  <Table size="small">
                    <TableHead>
                      <TableRow>
                        <TableCell>When</TableCell>
                        <TableCell>Movement</TableCell>
                        <TableCell>Item</TableCell>
                        <TableCell align="right">Qty</TableCell>
                        <TableCell align="right">Cost</TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {data.partsUsed.map((m) => (
                        <TableRow key={m.id}>
                          <TableCell>{formatDateTime(m.createdAt)}</TableCell>
                          <TableCell><StatusChip status={m.movementType} /></TableCell>
                          <TableCell>
                            {products.find((p) => p.id === m.productId)?.name
                              ?? `Item ${m.productId}`}
                          </TableCell>
                          <TableCell align="right">{quantity(m.quantity)}</TableCell>
                          <TableCell align="right">
                            {money(Number(m.quantity) * Number(m.unitCost))}
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                )}
              </SectionCard>
            )}

            {/* ------------------------------------------------------- photos */}
            <SectionCard
              title="Photographs"
              subtitle={`${data.photos.length} attached`}
            >
              <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ mb: 2 }}>
                <TextField
                  select label="Type" value={photoType} sx={{ width: 150 }}
                  onChange={(e) => setPhotoType(e.target.value as PhotoType)}
                >
                  {PHOTO_TYPES.map((t) => (
                    <MenuItem key={t} value={t}>{prettyEnum(t)}</MenuItem>
                  ))}
                </TextField>
                <TextField
                  label="Caption (optional)" value={photoCaption} sx={{ flex: 1 }}
                  onChange={(e) => setPhotoCaption(e.target.value)}
                />
                <Button
                  variant="outlined" startIcon={<AddPhotoIcon />} disabled={uploading}
                  onClick={() => fileInput.current?.click()}
                >
                  {uploading ? 'Uploading...' : 'Attach file'}
                </Button>
                <input
                  ref={fileInput} type="file" hidden
                  accept="image/*,application/pdf"
                  onChange={(e) => {
                    const file = e.target.files?.[0]
                    if (file) uploadPhoto(file)
                  }}
                />
              </Stack>

              {data.photos.length === 0 ? (
                <EmptyState
                  title="No photographs yet"
                  description="Before and after shots are what sell the next job. Attach them here."
                />
              ) : (
                <Grid container spacing={1.5}>
                  {data.photos.map((p) => (
                    <Grid key={p.id} size={{ xs: 6, sm: 4, md: 3 }}>
                      <Card sx={{ position: 'relative' }}>
                        {p.contentType?.startsWith('image/') ? (
                          <CardMedia
                            component="img" height={120}
                            image={`/api/job-cards/photos/${p.id}/file`}
                            alt={p.caption ?? 'photo'}
                            sx={{ objectFit: 'cover', cursor: 'pointer' }}
                            onClick={() =>
                              window.open(`/api/job-cards/photos/${p.id}/file`, '_blank')}
                          />
                        ) : (
                          <Box
                            sx={{
                              height: 120, display: 'flex', alignItems: 'center',
                              justifyContent: 'center', cursor: 'pointer',
                              bgcolor: 'rgba(255,255,255,0.04)',
                            }}
                            onClick={() =>
                              window.open(`/api/job-cards/photos/${p.id}/file`, '_blank')}
                          >
                            <Typography variant="caption">Document</Typography>
                          </Box>
                        )}
                        <Box sx={{ px: 1, py: 0.75 }}>
                          <Stack direction="row" justifyContent="space-between"
                                 alignItems="center">
                            <Chip label={prettyEnum(p.photoType)} size="small"
                                  sx={{ height: 18, fontSize: '0.6rem' }} />
                            {can('manageJobCards') && (
                              <Tooltip title="Remove">
                                <IconButton size="small"
                                            onClick={() => setDeletePhotoId(p.id)}>
                                  <DeleteIcon sx={{ fontSize: 15 }} />
                                </IconButton>
                              </Tooltip>
                            )}
                          </Stack>
                          {p.caption && (
                            <Typography variant="caption" color="text.secondary" noWrap
                                        display="block">
                              {p.caption}
                            </Typography>
                          )}
                        </Box>
                      </Card>
                    </Grid>
                  ))}
                </Grid>
              )}
            </SectionCard>

            {/* -------------------------------------------- team and advances */}
            <Grid container spacing={2}>
              <Grid size={{ xs: 12, md: 6 }}>
                <SectionCard title="Assigned to">
                  {data.assignedEmployees.length === 0 ? (
                    <Typography variant="body2" color="text.disabled">
                      Nobody is assigned to this job yet.
                    </Typography>
                  ) : (
                    <Stack spacing={1.5}>
                      {data.assignedEmployees.map((a) => (
                        <Stack key={a.id} direction="row" justifyContent="space-between"
                               alignItems="center">
                          <Stack>
                            <Typography variant="body2" fontWeight={600}>
                              {a.employeeName}
                            </Typography>
                            <Typography variant="caption" color="text.secondary">
                              {a.employeeCode}{a.roleInJob ? ` - ${a.roleInJob}` : ''}
                            </Typography>
                          </Stack>
                          {can('viewReports') && Number(a.commissionAmount) > 0 && (
                            <Chip label={money(a.commissionAmount)} size="small"
                                  color="primary" variant="outlined" />
                          )}
                        </Stack>
                      ))}
                    </Stack>
                  )}
                </SectionCard>
              </Grid>
              {can('recordPayments') && (
                <Grid size={{ xs: 12, md: 6 }}>
                  <SectionCard
                    title="Advances received"
                    subtitle={`${money(data.advanceReceived)} against this job`}
                  >
                    {data.advances.length === 0 ? (
                      <Typography variant="body2" color="text.disabled">
                        No advance has been taken for this job.
                      </Typography>
                    ) : (
                      <Stack spacing={1.25}>
                        {data.advances.map((p) => (
                          <Stack key={p.id} direction="row" justifyContent="space-between">
                            <Stack>
                              <Typography variant="body2">{p.receiptNumber}</Typography>
                              <Typography variant="caption" color="text.secondary">
                                {formatDate(p.paymentDate)} - {prettyEnum(p.paymentMode)}
                              </Typography>
                            </Stack>
                            <Typography variant="body2" fontWeight={600}>
                              {money(p.amount)}
                            </Typography>
                          </Stack>
                        ))}
                      </Stack>
                    )}
                  </SectionCard>
                </Grid>
              )}
            </Grid>
          </Stack>
        </Grid>
      </Grid>

      {/* ------------------------------------------------------------ dialogs */}
      <FormDialog
        open={partOpen}
        title="Issue parts to this job"
        onClose={() => setPartOpen(false)}
        onSubmit={issuePart}
        busy={busy}
        submitLabel="Issue from stock"
        submitDisabled={!partId || Number(partQty) <= 0}
      >
        {partError && <Alert severity="error">{partError}</Alert>}
        <Autocomplete
          options={products.filter((p) => p.active)}
          getOptionLabel={(p) =>
            `${p.name} (${p.sku}) - ${quantity(p.stockQuantity)} ${p.unit} on hand`}
          value={products.find((p) => p.id === partId) ?? null}
          onChange={(_, value) => setPartId(value?.id ?? null)}
          renderInput={(params) => <TextField {...params} label="Item" required autoFocus />}
        />
        <TextField
          label="Quantity" value={partQty} type="number" required fullWidth
          onChange={(e) => setPartQty(e.target.value)}
          helperText={partId
            ? `On hand: ${quantity(products.find((p) => p.id === partId)?.stockQuantity)} ${products.find((p) => p.id === partId)?.unit}`
            : ' '}
        />
        <TextField
          label="Note" value={partNote} fullWidth
          onChange={(e) => setPartNote(e.target.value)}
          helperText="Which panel, which part of the job."
        />
      </FormDialog>

      <FormDialog
        open={approvalOpen}
        title="Record the customer's approval"
        onClose={() => setApprovalOpen(false)}
        onSubmit={recordApproval}
        busy={busy}
        submitLabel="Record approval"
        maxWidth="xs"
      >
        <Alert severity="info" icon={<CheckCircleIcon />}>
          Confirms the customer agreed to the work and the estimate of
          {' '}{money(job.estimatedPrice)}.
        </Alert>
        <TextField
          label="How was it approved" value={approvalNote} fullWidth multiline minRows={2}
          onChange={(e) => setApprovalNote(e.target.value)}
          placeholder="Signed the job card / confirmed on WhatsApp / agreed on the phone"
          autoFocus
        />
      </FormDialog>

      <ConfirmDialog
        open={Boolean(deletePhotoId)}
        title="Remove this photograph?"
        message="The file will be deleted from this PC. This cannot be undone."
        confirmLabel="Remove" destructive
        onCancel={() => setDeletePhotoId(null)}
        onConfirm={removePhoto}
      />
    </Box>
  )
}
'''

FILES["src/pages/BookingsPage.tsx"] = '''import {
  Alert, Box, Button, Card, CardContent, Chip, Divider, Grid, IconButton, MenuItem,
  Stack, TextField, Tooltip, Typography,
} from '@mui/material'
import AddIcon from '@mui/icons-material/Add'
import EditIcon from '@mui/icons-material/EditOutlined'
import DeleteIcon from '@mui/icons-material/DeleteOutline'
import ArrowForwardIcon from '@mui/icons-material/ArrowForward'
import PhoneIcon from '@mui/icons-material/PhoneOutlined'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, errorMessage } from '../api/client'
import type { Booking, BookingStatus, DaySchedule } from '../api/types'
import { useApiData, useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { DataTable, type Column } from '../components/DataTable'
import { SectionCard } from '../components/SectionCard'
import { FormDialog } from '../components/FormDialog'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { StatusChip } from '../components/StatusChip'
import { ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { formatDate, isoToday } from '../util/format'

const STATUSES: BookingStatus[] = ['NEW', 'CONTACTED', 'SCHEDULED', 'CANCELLED', 'NO_SHOW']

const BLANK = {
  customerName: '', phone: '', vehicleInfo: '', serviceInterest: '',
  enquirySource: '', preferredDate: '', preferredSlot: '', notes: '', followUpDate: '',
}

const CONVERT_BLANK = {
  registrationNo: '', brand: '', model: '', color: '',
  yearOfManufacture: '', promisedDate: '', description: '',
}

export function BookingsPage() {
  const [statusFilter, setStatusFilter] = useState<BookingStatus | ''>('')
  const [scheduleDate, setScheduleDate] = useState(isoToday())

  const [dialogOpen, setDialogOpen] = useState(false)
  const [editing, setEditing] = useState<Booking | null>(null)
  const [form, setForm] = useState({ ...BLANK })
  const [formError, setFormError] = useState('')
  const [busy, setBusy] = useState(false)

  const [converting, setConverting] = useState<Booking | null>(null)
  const [convertForm, setConvertForm] = useState({ ...CONVERT_BLANK })
  const [convertError, setConvertError] = useState('')

  const [deleting, setDeleting] = useState<Booking | null>(null)

  const { items, loading, error, reload } = useApiList<Booking>('/bookings',
    statusFilter ? { status: statusFilter } : undefined)
  const { items: slots } = useApiList<string>('/bookings/slots')
  const { items: sources } = useApiList<string>('/customers/enquiry-sources')
  const { items: brands } = useApiList<string>('/vehicles/brands')
  const { data: schedule, reload: reloadSchedule } =
    useApiData<DaySchedule>('/bookings/schedule', { date: scheduleDate })
  const { items: followUps, reload: reloadFollowUps } =
    useApiList<Booking>('/bookings/follow-ups')

  const toast = useToast()
  const navigate = useNavigate()

  const refreshAll = () => { reload(); reloadSchedule(); reloadFollowUps() }

  const openCreate = () => {
    setEditing(null)
    setForm({ ...BLANK, preferredDate: scheduleDate })
    setFormError('')
    setDialogOpen(true)
  }

  const openEdit = (b: Booking) => {
    setEditing(b)
    setForm({
      customerName: b.customerName, phone: b.phone,
      vehicleInfo: b.vehicleInfo ?? '', serviceInterest: b.serviceInterest ?? '',
      enquirySource: b.enquirySource ?? '', preferredDate: b.preferredDate ?? '',
      preferredSlot: b.preferredSlot ?? '', notes: b.notes ?? '',
      followUpDate: b.followUpDate ?? '',
    })
    setFormError('')
    setDialogOpen(true)
  }

  const save = async () => {
    setFormError('')
    setBusy(true)
    const payload = {
      ...form,
      preferredDate: form.preferredDate || null,
      preferredSlot: form.preferredSlot || null,
      followUpDate: form.followUpDate || null,
    }
    try {
      if (editing) {
        await api.put(`/bookings/${editing.id}`, payload)
        toast.success('Enquiry updated.')
      } else {
        await api.post('/bookings', payload)
        toast.success('Enquiry recorded.')
      }
      setDialogOpen(false)
      refreshAll()
    } catch (e) {
      setFormError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const changeStatus = async (b: Booking, status: BookingStatus) => {
    try {
      await api.post(`/bookings/${b.id}/status`, { status })
      toast.success(`Marked ${status.toLowerCase().replace('_', ' ')}.`)
      refreshAll()
    } catch (e) {
      toast.error(errorMessage(e))
    }
  }

  const openConvert = (b: Booking) => {
    setConverting(b)
    setConvertForm({
      ...CONVERT_BLANK,
      description: b.serviceInterest ?? '',
      model: b.vehicleInfo ?? '',
    })
    setConvertError('')
  }

  const convert = async () => {
    if (!converting) return
    setConvertError('')
    setBusy(true)
    try {
      const { data } = await api.post(`/bookings/${converting.id}/convert`, {
        ...convertForm,
        yearOfManufacture: convertForm.yearOfManufacture
          ? Number(convertForm.yearOfManufacture) : null,
        promisedDate: convertForm.promisedDate || null,
      })
      toast.success(`Job card ${data.jobNumber} opened.`)
      setConverting(null)
      refreshAll()
      navigate(`/job-cards/${data.id}`)
    } catch (e) {
      setConvertError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const remove = async () => {
    if (!deleting) return
    setBusy(true)
    try {
      await api.delete(`/bookings/${deleting.id}`)
      toast.success('Enquiry removed.')
      setDeleting(null)
      refreshAll()
    } catch (e) {
      toast.error(errorMessage(e))
      setDeleting(null)
    } finally {
      setBusy(false)
    }
  }

  const columns: Column<Booking>[] = [
    { key: 'customer', label: 'Caller', value: (b) => b.customerName,
      render: (b) => (
        <Stack>
          <Typography variant="body2" fontWeight={600}>{b.customerName}</Typography>
          <Stack direction="row" spacing={0.5} alignItems="center">
            <PhoneIcon sx={{ fontSize: 12, color: 'text.disabled' }} />
            <Typography variant="caption" color="text.secondary">{b.phone}</Typography>
          </Stack>
        </Stack>
      ) },
    { key: 'vehicle', label: 'Vehicle', value: (b) => b.vehicleInfo ?? '',
      render: (b) => b.vehicleInfo ?? '-', hideBelow: 'sm' },
    { key: 'interest', label: 'Interested in', value: (b) => b.serviceInterest ?? '',
      render: (b) => (
        <Typography variant="body2" noWrap sx={{ maxWidth: 220 }}>
          {b.serviceInterest ?? '-'}
        </Typography>
      ) },
    { key: 'when', label: 'Preferred', value: (b) => b.preferredDate ?? '',
      render: (b) => (
        <Stack>
          <Typography variant="body2">{formatDate(b.preferredDate)}</Typography>
          {b.preferredSlot && (
            <Typography variant="caption" color="text.secondary">{b.preferredSlot}</Typography>
          )}
        </Stack>
      ) },
    { key: 'source', label: 'Source', value: (b) => b.enquirySource ?? '',
      render: (b) => b.enquirySource ?? '-', hideBelow: 'lg' },
    { key: 'status', label: 'Status', value: (b) => b.status,
      render: (b) => <StatusChip status={b.status} /> },
    { key: 'followUp', label: 'Follow up', value: (b) => b.followUpDate ?? '',
      hideBelow: 'lg', render: (b) => formatDate(b.followUpDate) },
    { key: 'actions', label: '', align: 'right', sortable: false, width: 150,
      render: (b) => (
        <Stack direction="row" spacing={0.5} justifyContent="flex-end">
          {b.status !== 'CONVERTED' && (
            <>
              <Tooltip title="Convert to a job card">
                <IconButton size="small" color="primary" onClick={() => openConvert(b)}>
                  <ArrowForwardIcon fontSize="small" />
                </IconButton>
              </Tooltip>
              <Tooltip title="Edit">
                <IconButton size="small" onClick={() => openEdit(b)}>
                  <EditIcon fontSize="small" />
                </IconButton>
              </Tooltip>
              <Tooltip title="Remove">
                <IconButton size="small" color="error" onClick={() => setDeleting(b)}>
                  <DeleteIcon fontSize="small" />
                </IconButton>
              </Tooltip>
            </>
          )}
          {b.status === 'CONVERTED' && b.convertedJobCardId && (
            <Button size="small" onClick={() => navigate(`/job-cards/${b.convertedJobCardId}`)}>
              Job card
            </Button>
          )}
        </Stack>
      ) },
  ]

  if (error) return <ErrorState message={error} onRetry={reload} />

  return (
    <Box>
      <PageHeader
        title="Bookings and enquiries"
        subtitle="Every call recorded, nothing forgotten"
        actions={
          <>
            <TextField
              select size="small" value={statusFilter} sx={{ width: 170 }}
              onChange={(e) => setStatusFilter(e.target.value as BookingStatus | '')}
            >
              <MenuItem value="">All enquiries</MenuItem>
              {STATUSES.map((s) => (
                <MenuItem key={s} value={s}>{s.replace('_', ' ')}</MenuItem>
              ))}
              <MenuItem value="CONVERTED">Converted</MenuItem>
            </TextField>
            <Button variant="contained" startIcon={<AddIcon />} onClick={openCreate}>
              Record enquiry
            </Button>
          </>
        }
      />

      <Grid container spacing={2} sx={{ mb: 3 }}>
        <Grid size={{ xs: 12, lg: 7 }}>
          <SectionCard
            title="Bay availability"
            subtitle={schedule ? `${schedule.totalBookings} booking(s) that day` : ''}
            actions={
              <TextField
                type="date" size="small" value={scheduleDate}
                onChange={(e) => setScheduleDate(e.target.value)}
                slotProps={{ inputLabel: { shrink: true } }}
                sx={{ width: 160 }}
              />
            }
          >
            <Grid container spacing={1}>
              {(schedule?.slots ?? []).map((s) => (
                <Grid key={s.slot} size={{ xs: 6, sm: 4, md: 3 }}>
                  <Card
                    sx={{
                      borderColor: s.available ? 'rgba(52,194,123,0.4)' : 'rgba(240,72,75,0.4)',
                      bgcolor: s.available ? 'rgba(52,194,123,0.07)' : 'rgba(240,72,75,0.07)',
                    }}
                  >
                    <CardContent sx={{ py: 1.25, px: 1.5, '&:last-child': { pb: 1.25 } }}>
                      <Typography variant="body2" fontWeight={700}>{s.slot}</Typography>
                      <Typography
                        variant="caption"
                        color={s.available ? 'success.main' : 'error.main'}
                      >
                        {s.available
                          ? `${s.capacity - s.booked} of ${s.capacity} free`
                          : 'Full'}
                      </Typography>
                    </CardContent>
                  </Card>
                </Grid>
              ))}
            </Grid>
          </SectionCard>
        </Grid>

        <Grid size={{ xs: 12, lg: 5 }}>
          <SectionCard
            title="Follow-ups due"
            subtitle={`${followUps.length} enquiry(ies) waiting on a call`}
          >
            {followUps.length === 0 ? (
              <Typography variant="body2" color="text.disabled">
                Nothing is due. Set a follow-up date on an enquiry to be reminded here.
              </Typography>
            ) : (
              <Stack spacing={1.25} divider={<Divider />}>
                {followUps.map((b) => (
                  <Stack key={b.id} direction="row" justifyContent="space-between"
                         alignItems="center">
                    <Stack sx={{ minWidth: 0 }}>
                      <Typography variant="body2" fontWeight={600} noWrap>
                        {b.customerName}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {b.phone} - due {formatDate(b.followUpDate)}
                      </Typography>
                    </Stack>
                    <Stack direction="row" spacing={0.5}>
                      <Button size="small" onClick={() => changeStatus(b, 'CONTACTED')}>
                        Called
                      </Button>
                      <Button size="small" variant="outlined" onClick={() => openConvert(b)}>
                        Book in
                      </Button>
                    </Stack>
                  </Stack>
                ))}
              </Stack>
            )}
          </SectionCard>
        </Grid>
      </Grid>

      <DataTable
        columns={columns} rows={items} loading={loading}
        getRowKey={(b) => b.id}
        initialSort={{ key: 'when', direction: 'desc' }}
        emptyTitle="No enquiries recorded"
        emptyDescription="Record every call, even the ones that do not book. The source report tells you where the work comes from."
        emptyAction={<Button variant="contained" onClick={openCreate}>Record an enquiry</Button>}
      />

      <FormDialog
        open={dialogOpen}
        title={editing ? 'Edit enquiry' : 'Record an enquiry'}
        onClose={() => setDialogOpen(false)}
        onSubmit={save}
        busy={busy}
        submitDisabled={!form.customerName.trim() || form.phone.replace(/\\D/g, '').length < 7}
      >
        {formError && <Alert severity="error">{formError}</Alert>}
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Caller name" value={form.customerName} required autoFocus fullWidth
            onChange={(e) => setForm({ ...form, customerName: e.target.value })}
          />
          <TextField
            label="Phone" value={form.phone} required fullWidth
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
          />
        </Stack>
        <TextField
          label="Vehicle" value={form.vehicleInfo} fullWidth
          onChange={(e) => setForm({ ...form, vehicleInfo: e.target.value })}
          placeholder="Maruti Swift, white"
        />
        <TextField
          label="What they want" value={form.serviceInterest} fullWidth multiline minRows={2}
          onChange={(e) => setForm({ ...form, serviceInterest: e.target.value })}
        />
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Preferred date" type="date" value={form.preferredDate} fullWidth
            onChange={(e) => setForm({ ...form, preferredDate: e.target.value })}
            slotProps={{ inputLabel: { shrink: true } }}
          />
          <TextField
            label="Slot" value={form.preferredSlot} fullWidth select
            onChange={(e) => setForm({ ...form, preferredSlot: e.target.value })}
          >
            <MenuItem value="">No particular time</MenuItem>
            {slots.map((s) => <MenuItem key={s} value={s}>{s}</MenuItem>)}
          </TextField>
        </Stack>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="How did they find us" value={form.enquirySource} fullWidth select
            onChange={(e) => setForm({ ...form, enquirySource: e.target.value })}
          >
            <MenuItem value="">Not recorded</MenuItem>
            {sources.map((s) => <MenuItem key={s} value={s}>{s}</MenuItem>)}
          </TextField>
          <TextField
            label="Follow up on" type="date" value={form.followUpDate} fullWidth
            onChange={(e) => setForm({ ...form, followUpDate: e.target.value })}
            slotProps={{ inputLabel: { shrink: true } }}
          />
        </Stack>
        <TextField
          label="Notes" value={form.notes} fullWidth multiline minRows={2}
          onChange={(e) => setForm({ ...form, notes: e.target.value })}
        />
      </FormDialog>

      <FormDialog
        open={Boolean(converting)}
        title={converting ? `Book in ${converting.customerName}` : ''}
        onClose={() => setConverting(null)}
        onSubmit={convert}
        busy={busy}
        submitLabel="Open job card"
        submitDisabled={convertForm.registrationNo.trim().length < 4}
      >
        {convertError && <Alert severity="error">{convertError}</Alert>}
        <Alert severity="info">
          This creates the customer and vehicle if they are not already on file,
          then opens a job card.
        </Alert>
        <TextField
          label="Registration number" value={convertForm.registrationNo} required autoFocus
          fullWidth
          onChange={(e) =>
            setConvertForm({ ...convertForm, registrationNo: e.target.value.toUpperCase() })}
        />
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Brand" value={convertForm.brand} fullWidth select
            onChange={(e) => setConvertForm({ ...convertForm, brand: e.target.value })}
          >
            <MenuItem value="">Not recorded</MenuItem>
            {brands.map((b) => <MenuItem key={b} value={b}>{b}</MenuItem>)}
          </TextField>
          <TextField
            label="Model" value={convertForm.model} fullWidth
            onChange={(e) => setConvertForm({ ...convertForm, model: e.target.value })}
          />
        </Stack>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Colour" value={convertForm.color} fullWidth
            onChange={(e) => setConvertForm({ ...convertForm, color: e.target.value })}
          />
          <TextField
            label="Year" type="number" value={convertForm.yearOfManufacture} fullWidth
            onChange={(e) =>
              setConvertForm({ ...convertForm, yearOfManufacture: e.target.value })}
          />
        </Stack>
        <TextField
          label="Promised delivery" type="date" value={convertForm.promisedDate} fullWidth
          onChange={(e) => setConvertForm({ ...convertForm, promisedDate: e.target.value })}
          slotProps={{ inputLabel: { shrink: true }, htmlInput: { min: isoToday() } }}
        />
        <TextField
          label="Work requested" value={convertForm.description} fullWidth multiline minRows={2}
          onChange={(e) => setConvertForm({ ...convertForm, description: e.target.value })}
        />
      </FormDialog>

      <ConfirmDialog
        open={Boolean(deleting)}
        title="Remove this enquiry?"
        message={deleting
          ? `The enquiry from ${deleting.customerName} will be deleted. Converted enquiries cannot be removed.`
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
