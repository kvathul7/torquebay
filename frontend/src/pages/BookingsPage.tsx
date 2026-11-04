import {
  Alert, Box, Button, Card, CardContent, Divider, IconButton, MenuItem, Stack, TextField, Tooltip, Typography,
} from '@mui/material'
import Grid from '@mui/material/Grid2'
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
        submitDisabled={!form.customerName.trim() || form.phone.replace(/\D/g, '').length < 7}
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
