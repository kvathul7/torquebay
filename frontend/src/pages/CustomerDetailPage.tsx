import {
  Box, Button, Chip, Divider, LinearProgress, Stack, Tab, Tabs, Typography,
} from '@mui/material'
import Grid from '@mui/material/Grid2'
import ArrowBackIcon from '@mui/icons-material/ArrowBack'
import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import type { Invoice, JobCard, Payment, Vehicle } from '../api/types'
import { useApiData } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { SectionCard } from '../components/SectionCard'
import { LabelValue } from '../components/LabelValue'
import { StatCard } from '../components/StatCard'
import { StatusChip } from '../components/StatusChip'
import { DataTable, type Column } from '../components/DataTable'
import { ErrorState } from '../components/EmptyState'
import { formatDate, money, prettyEnum } from '../util/format'

interface CustomerHistory {
  customer: {
    id: number; name: string; phone: string; altPhone?: string; email?: string
    address?: string; city?: string; enquirySource?: string; notes?: string; createdAt?: string
  }
  vehicles: Vehicle[]
  jobCards: JobCard[]
  invoices: Invoice[]
  payments: Payment[]
  lifetimeBilled: number
  lifetimePaid: number
  outstanding: number
}

export function CustomerDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [tab, setTab] = useState(0)
  const { data, loading, error, reload } =
    useApiData<CustomerHistory>(`/customers/${id}/history`)

  if (loading) return <LinearProgress />
  if (error) return <ErrorState message={error} onRetry={reload} />
  if (!data) return null

  const c = data.customer

  const vehicleColumns: Column<Vehicle>[] = [
    { key: 'reg', label: 'Registration', render: (v) => (
      <Typography variant="body2" fontWeight={700}>{v.registrationNo}</Typography>
    ) },
    { key: 'vehicle', label: 'Vehicle',
      render: (v) => [v.brand, v.model].filter(Boolean).join(' ') || '-' },
    { key: 'color', label: 'Colour', render: (v) => v.color ?? '-' },
    { key: 'year', label: 'Year', render: (v) => v.yearOfManufacture ?? '-' },
  ]

  const jobColumns: Column<JobCard>[] = [
    { key: 'job', label: 'Job', render: (j) => (
      <Typography variant="body2" fontWeight={700}>{j.jobNumber}</Typography>
    ) },
    { key: 'description', label: 'Work', render: (j) => (
      <Typography variant="body2" noWrap sx={{ maxWidth: 320 }}>
        {j.description ?? '-'}
      </Typography>
    ) },
    { key: 'status', label: 'Status', render: (j) => <StatusChip status={j.status} /> },
    { key: 'promised', label: 'Promised', render: (j) => formatDate(j.promisedDate) },
    { key: 'estimate', label: 'Estimate', align: 'right',
      value: (j) => Number(j.estimatedPrice), render: (j) => money(j.estimatedPrice) },
  ]

  const invoiceColumns: Column<Invoice>[] = [
    { key: 'number', label: 'Invoice', render: (i) => (
      <Typography variant="body2" fontWeight={700}>{i.invoiceNumber}</Typography>
    ) },
    { key: 'date', label: 'Date', render: (i) => formatDate(i.invoiceDate) },
    { key: 'status', label: 'Status', render: (i) => <StatusChip status={i.status} /> },
    { key: 'total', label: 'Total', align: 'right',
      value: (i) => Number(i.total), render: (i) => money(i.total) },
    { key: 'paid', label: 'Paid', align: 'right',
      value: (i) => Number(i.amountPaid), render: (i) => money(i.amountPaid) },
    { key: 'balance', label: 'Balance', align: 'right',
      value: (i) => Number(i.balanceDue),
      render: (i) => (
        <Typography variant="body2"
                    color={Number(i.balanceDue) > 0 ? 'error.main' : 'text.secondary'}>
          {money(i.balanceDue)}
        </Typography>
      ) },
  ]

  const paymentColumns: Column<Payment>[] = [
    { key: 'receipt', label: 'Receipt', render: (p) => p.receiptNumber },
    { key: 'date', label: 'Date', render: (p) => formatDate(p.paymentDate) },
    { key: 'mode', label: 'Mode', render: (p) => prettyEnum(p.paymentMode) },
    { key: 'ref', label: 'Reference', render: (p) => p.referenceNo ?? '-' },
    { key: 'type', label: 'Type',
      render: (p) => p.advance ? <Chip label="Advance" size="small" color="info" /> : 'Against invoice' },
    { key: 'amount', label: 'Amount', align: 'right',
      value: (p) => Number(p.amount), render: (p) => money(p.amount) },
  ]

  return (
    <Box>
      <PageHeader
        title={c.name}
        subtitle={[c.phone, c.city].filter(Boolean).join('  -  ')}
        crumbs={[{ label: 'Customers', to: '/customers' }, { label: c.name }]}
        actions={
          <Button startIcon={<ArrowBackIcon />} onClick={() => navigate('/customers')}
                  variant="outlined" size="small">
            Back
          </Button>
        }
      />

      <Grid container spacing={2} sx={{ mb: 3 }}>
        <Grid size={{ xs: 12, sm: 6, lg: 3 }}>
          <StatCard label="Lifetime billed" value={money(data.lifetimeBilled)} tone="accent" />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, lg: 3 }}>
          <StatCard label="Lifetime paid" value={money(data.lifetimePaid)} tone="success" />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, lg: 3 }}>
          <StatCard
            label="Outstanding" value={money(data.outstanding)}
            tone={Number(data.outstanding) > 0 ? 'error' : 'default'}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 6, lg: 3 }}>
          <StatCard
            label="Visits" value={data.jobCards.length}
            hint={`${data.vehicles.length} vehicle(s) registered`}
          />
        </Grid>
      </Grid>

      <Grid container spacing={2}>
        <Grid size={{ xs: 12, lg: 4 }}>
          <SectionCard title="Contact details">
            <Stack spacing={2}>
              <LabelValue label="Phone" value={c.phone} />
              {c.altPhone && <LabelValue label="Alternate phone" value={c.altPhone} />}
              <LabelValue label="Email" value={c.email || '-'} />
              <LabelValue label="Address" value={c.address || '-'} />
              <LabelValue label="Town or city" value={c.city || '-'} />
              <LabelValue label="Enquiry source" value={c.enquirySource || '-'} />
              <LabelValue label="Customer since" value={formatDate(c.createdAt)} />
              <Divider />
              <LabelValue label="Follow-up notes" value={c.notes || 'None recorded'} />
            </Stack>
          </SectionCard>
        </Grid>

        <Grid size={{ xs: 12, lg: 8 }}>
          <Box sx={{ mb: 2 }}>
            <Tabs value={tab} onChange={(_, v) => setTab(v)}>
              <Tab label={`Vehicles (${data.vehicles.length})`} />
              <Tab label={`Job cards (${data.jobCards.length})`} />
              <Tab label={`Invoices (${data.invoices.length})`} />
              <Tab label={`Payments (${data.payments.length})`} />
            </Tabs>
          </Box>

          {tab === 0 && (
            <DataTable
              columns={vehicleColumns} rows={data.vehicles}
              getRowKey={(v) => v.id}
              onRowClick={(v) => navigate(`/vehicles/${v.id}`)}
              emptyTitle="No vehicles registered"
              emptyDescription="Register a vehicle before opening a job card."
            />
          )}
          {tab === 1 && (
            <DataTable
              columns={jobColumns} rows={data.jobCards}
              getRowKey={(j) => j.id}
              onRowClick={(j) => navigate(`/job-cards/${j.id}`)}
              emptyTitle="No job cards yet"
            />
          )}
          {tab === 2 && (
            <DataTable
              columns={invoiceColumns} rows={data.invoices}
              getRowKey={(i) => i.id}
              onRowClick={(i) => navigate(`/invoices/${i.id}`)}
              emptyTitle="No invoices raised"
            />
          )}
          {tab === 3 && (
            <DataTable
              columns={paymentColumns} rows={data.payments}
              getRowKey={(p) => p.id}
              emptyTitle="No payments recorded"
            />
          )}
        </Grid>
      </Grid>
    </Box>
  )
}
