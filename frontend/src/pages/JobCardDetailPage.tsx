import {
  Alert, Autocomplete, Box, Button, Card, CardMedia, Chip, Divider, IconButton, LinearProgress, MenuItem, Slider, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField, Tooltip, Typography,
} from '@mui/material'
import Grid from '@mui/material/Grid2'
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
