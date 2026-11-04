import {
  Box, Button, Card, CardMedia, Chip, LinearProgress, Stack, Typography,
} from '@mui/material'
import Grid from '@mui/material/Grid2'
import ArrowBackIcon from '@mui/icons-material/ArrowBack'
import { useNavigate, useParams } from 'react-router-dom'
import type { JobPhoto, Vehicle } from '../api/types'
import { useApiData } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { SectionCard } from '../components/SectionCard'
import { LabelValue } from '../components/LabelValue'
import { StatusChip } from '../components/StatusChip'
import { EmptyState, ErrorState } from '../components/EmptyState'
import { formatDate, formatDateTime } from '../util/format'

interface PastModification {
  jobCardId: number
  jobNumber: string
  status: string
  description?: string
  deliveredAt?: string
  beforePhotos: JobPhoto[]
  afterPhotos: JobPhoto[]
}

interface VehicleDetail {
  vehicle: Vehicle
  customerName: string
  customerPhone: string
  history: PastModification[]
}

function PhotoStrip({ title, photos }: { title: string; photos: JobPhoto[] }) {
  if (photos.length === 0) return null
  return (
    <Box>
      <Typography variant="overline" color="text.secondary">{title}</Typography>
      <Stack direction="row" spacing={1} sx={{ mt: 0.5, overflowX: 'auto', pb: 1 }}>
        {photos.map((p) => (
          <Card key={p.id} sx={{ width: 148, flexShrink: 0 }}>
            <CardMedia
              component="img"
              height={100}
              image={`/api/job-cards/photos/${p.id}/file`}
              alt={p.caption ?? p.originalName ?? 'photo'}
              sx={{ objectFit: 'cover', cursor: 'pointer' }}
              onClick={() => window.open(`/api/job-cards/photos/${p.id}/file`, '_blank')}
            />
            {p.caption && (
              <Typography variant="caption" sx={{ px: 1, py: 0.5, display: 'block' }} noWrap>
                {p.caption}
              </Typography>
            )}
          </Card>
        ))}
      </Stack>
    </Box>
  )
}

export function VehicleDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { data, loading, error, reload } = useApiData<VehicleDetail>(`/vehicles/${id}/detail`)

  if (loading) return <LinearProgress />
  if (error) return <ErrorState message={error} onRetry={reload} />
  if (!data) return null

  const v = data.vehicle

  return (
    <Box>
      <PageHeader
        title={v.registrationNo}
        subtitle={[v.brand, v.model, v.color].filter(Boolean).join(' ')}
        crumbs={[{ label: 'Vehicles', to: '/vehicles' }, { label: v.registrationNo }]}
        actions={
          <Button startIcon={<ArrowBackIcon />} variant="outlined" size="small"
                  onClick={() => navigate('/vehicles')}>
            Back
          </Button>
        }
      />

      <Grid container spacing={2}>
        <Grid size={{ xs: 12, lg: 4 }}>
          <SectionCard title="Vehicle">
            <Stack spacing={2}>
              <LabelValue label="Registration" value={v.registrationNo} mono />
              <LabelValue label="Brand" value={v.brand || '-'} />
              <LabelValue label="Model" value={v.model || '-'} />
              <LabelValue label="Colour" value={v.color || '-'} />
              <LabelValue label="Year" value={v.yearOfManufacture ?? '-'} />
              <LabelValue label="Chassis / VIN" value={v.vin || '-'} mono />
              <LabelValue label="Registered" value={formatDate(v.createdAt)} />
              <LabelValue label="Notes" value={v.notes || 'None recorded'} />
            </Stack>
          </SectionCard>

          <Box sx={{ mt: 2 }}>
            <SectionCard
              title="Owner"
              actions={
                <Button size="small" onClick={() => navigate(`/customers/${v.customerId}`)}>
                  Open
                </Button>
              }
            >
              <Stack spacing={2}>
                <LabelValue label="Name" value={data.customerName} />
                <LabelValue label="Phone" value={data.customerPhone} />
              </Stack>
            </SectionCard>
          </Box>
        </Grid>

        <Grid size={{ xs: 12, lg: 8 }}>
          <SectionCard
            title="Modification history"
            subtitle={`${data.history.length} job card(s) on this vehicle`}
          >
            {data.history.length === 0 ? (
              <EmptyState
                title="No work recorded yet"
                description="Job cards raised against this vehicle will appear here with their before and after photographs."
              />
            ) : (
              <Stack spacing={2.5} divider={<Box sx={{ borderTop: '1px solid rgba(255,255,255,0.07)' }} />}>
                {data.history.map((h) => (
                  <Box key={h.jobCardId}>
                    <Stack direction="row" spacing={1.5} alignItems="center" sx={{ mb: 1 }}>
                      <Typography
                        variant="body2" fontWeight={700}
                        sx={{ cursor: 'pointer', '&:hover': { color: 'primary.main' } }}
                        onClick={() => navigate(`/job-cards/${h.jobCardId}`)}
                      >
                        {h.jobNumber}
                      </Typography>
                      <StatusChip status={h.status} />
                      {h.deliveredAt && (
                        <Chip label={`Delivered ${formatDateTime(h.deliveredAt)}`} size="small"
                              variant="outlined" sx={{ height: 20, fontSize: '0.65rem' }} />
                      )}
                    </Stack>
                    {h.description && (
                      <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
                        {h.description}
                      </Typography>
                    )}
                    <Stack spacing={1.5}>
                      <PhotoStrip title="Before" photos={h.beforePhotos} />
                      <PhotoStrip title="After" photos={h.afterPhotos} />
                      {h.beforePhotos.length === 0 && h.afterPhotos.length === 0 && (
                        <Typography variant="caption" color="text.disabled">
                          No photographs were attached to this job.
                        </Typography>
                      )}
                    </Stack>
                  </Box>
                ))}
              </Stack>
            )}
          </SectionCard>
        </Grid>
      </Grid>
    </Box>
  )
}
