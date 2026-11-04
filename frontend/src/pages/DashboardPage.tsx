import {
  Box, Button, Chip, Divider, LinearProgress, List, ListItemButton, ListItemText, Stack, Typography,
} from '@mui/material'
import Grid from '@mui/material/Grid2'
import {
  BarElement, CategoryScale, Chart as ChartJS, Filler, Legend, LinearScale, LineElement,
  PointElement, Tooltip as ChartTooltip, ArcElement,
} from 'chart.js'
import { Bar, Doughnut, Line } from 'react-chartjs-2'
import DirectionsCarIcon from '@mui/icons-material/DirectionsCarFilledOutlined'
import HandymanIcon from '@mui/icons-material/HandymanOutlined'
import DoneAllIcon from '@mui/icons-material/DoneAll'
import WarningAmberIcon from '@mui/icons-material/WarningAmber'
import PaymentsIcon from '@mui/icons-material/PaymentsOutlined'
import SavingsIcon from '@mui/icons-material/SavingsOutlined'
import TrendingUpIcon from '@mui/icons-material/TrendingUp'
import Inventory2Icon from '@mui/icons-material/Inventory2Outlined'
import RefreshIcon from '@mui/icons-material/Refresh'
import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, errorMessage } from '../api/client'
import type { DashboardSnapshot } from '../api/types'
import { PageHeader } from '../components/PageHeader'
import { StatCard } from '../components/StatCard'
import { SectionCard } from '../components/SectionCard'
import { StatusChip } from '../components/StatusChip'
import { EmptyState, ErrorState } from '../components/EmptyState'
import { useAuth } from '../auth/AuthContext'
import { ACCENT } from '../theme'
import { formatDate, formatDateTime, money, moneyShort, quantity } from '../util/format'

ChartJS.register(
  CategoryScale, LinearScale, PointElement, LineElement, BarElement, ArcElement,
  Filler, ChartTooltip, Legend,
)

const GRID = 'rgba(255,255,255,0.06)'
const TICK = '#9AA3AF'

export function DashboardPage() {
  const [snapshot, setSnapshot] = useState<DashboardSnapshot | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const navigate = useNavigate()
  const { user, can } = useAuth()

  const load = useCallback(async () => {
    setError('')
    try {
      const { data } = await api.get<DashboardSnapshot>('/dashboard')
      setSnapshot(data)
    } catch (e) {
      setError(errorMessage(e))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    load()
    // The workshop leaves this screen up all day, so keep it current.
    const timer = window.setInterval(load, 90000)
    return () => window.clearInterval(timer)
  }, [load])

  if (loading) return <LinearProgress />
  if (error) return <ErrorState message={error} onRetry={load} />
  if (!snapshot) return null

  const { counters, money: m, revenueTrend, jobsByStatus } = snapshot
  const showMoney = can('viewReports')

  const trendData = {
    labels: revenueTrend.map((p) => p.label),
    datasets: [
      {
        label: 'Billed',
        data: revenueTrend.map((p) => p.revenue),
        borderColor: ACCENT,
        backgroundColor: 'rgba(255,107,26,0.16)',
        fill: true,
        tension: 0.35,
        borderWidth: 2,
        pointRadius: 0,
        pointHoverRadius: 4,
      },
      {
        label: 'Collected',
        data: revenueTrend.map((p) => p.collected),
        borderColor: '#4FA8FF',
        backgroundColor: 'transparent',
        tension: 0.35,
        borderWidth: 2,
        pointRadius: 0,
        pointHoverRadius: 4,
      },
      {
        label: 'Expenses',
        data: revenueTrend.map((p) => p.expenses),
        borderColor: '#F0484B',
        backgroundColor: 'transparent',
        borderDash: [5, 4],
        tension: 0.35,
        borderWidth: 1.5,
        pointRadius: 0,
      },
    ],
  }

  const activeStatuses = jobsByStatus.filter(
    (s) => s.count > 0 && s.status !== 'DELIVERED' && s.status !== 'CANCELLED',
  )

  const statusData = {
    labels: activeStatuses.map((s) => s.label),
    datasets: [{
      data: activeStatuses.map((s) => s.count),
      backgroundColor: ['#6B7280', '#4FA8FF', ACCENT, '#F5A524', '#A78BFA', '#34C27B'],
      borderColor: '#15181D',
      borderWidth: 2,
    }],
  }

  const monthBars = {
    labels: ['Billed', 'Collected', 'Parts cost', 'Expenses', 'Est. profit'],
    datasets: [{
      label: 'This month',
      data: [m.revenueThisMonth, m.collectedThisMonth, m.partsCostThisMonth,
             m.expensesThisMonth, m.estimatedProfitThisMonth],
      backgroundColor: [ACCENT, '#4FA8FF', '#F5A524', '#F0484B', '#34C27B'],
      borderRadius: 6,
      barThickness: 34,
    }],
  }

  return (
    <Box>
      <PageHeader
        title={`Good day, ${user?.fullName?.split(' ')[0] ?? 'there'}`}
        subtitle={`Workshop status for ${formatDate(snapshot.today)}`}
        actions={
          <Button startIcon={<RefreshIcon />} onClick={load} variant="outlined" size="small">
            Refresh
          </Button>
        }
      />

      {/* --- operations tiles ------------------------------------------- */}
      <Grid container spacing={2} sx={{ mb: 2 }}>
        <Grid size={{ xs: 6, sm: 4, lg: 2 }}>
          <StatCard
            label="Bookings today" value={counters.bookingsToday}
            icon={<DirectionsCarIcon fontSize="small" />}
            onClick={() => navigate('/bookings')}
          />
        </Grid>
        <Grid size={{ xs: 6, sm: 4, lg: 2 }}>
          <StatCard
            label="Active jobs" value={counters.activeJobs} tone="accent"
            icon={<HandymanIcon fontSize="small" />}
            onClick={() => navigate('/job-cards')}
          />
        </Grid>
        <Grid size={{ xs: 6, sm: 4, lg: 2 }}>
          <StatCard
            label="Ready to deliver" value={counters.readyForDelivery} tone="success"
            icon={<DoneAllIcon fontSize="small" />}
            onClick={() => navigate('/job-cards')}
          />
        </Grid>
        <Grid size={{ xs: 6, sm: 4, lg: 2 }}>
          <StatCard
            label="Delayed" value={counters.delayedJobs}
            tone={counters.delayedJobs > 0 ? 'error' : 'default'}
            icon={<WarningAmberIcon fontSize="small" />}
            onClick={() => navigate('/job-cards')}
          />
        </Grid>
        <Grid size={{ xs: 6, sm: 4, lg: 2 }}>
          <StatCard
            label="Delivered today" value={counters.completedToday}
            hint={`${counters.completedThisMonth} this month`}
            icon={<DoneAllIcon fontSize="small" />}
          />
        </Grid>
        <Grid size={{ xs: 6, sm: 4, lg: 2 }}>
          <StatCard
            label="Low stock" value={counters.lowStockItems}
            tone={counters.lowStockItems > 0 ? 'warning' : 'default'}
            icon={<Inventory2Icon fontSize="small" />}
            onClick={() => can('manageInventory') ? navigate('/inventory') : undefined}
          />
        </Grid>
      </Grid>

      {/* --- money tiles, hidden from STAFF ----------------------------- */}
      {showMoney && (
        <Grid container spacing={2} sx={{ mb: 3 }}>
          <Grid size={{ xs: 12, sm: 6, lg: 3 }}>
            <StatCard
              label="Billed this month" value={moneyShort(m.revenueThisMonth)}
              hint={`Today ${moneyShort(m.revenueToday)}`} tone="accent"
              icon={<TrendingUpIcon fontSize="small" />}
            />
          </Grid>
          <Grid size={{ xs: 12, sm: 6, lg: 3 }}>
            <StatCard
              label="Collected this month" value={moneyShort(m.collectedThisMonth)}
              hint={`Today ${moneyShort(m.collectedToday)}`} tone="success"
              icon={<PaymentsIcon fontSize="small" />}
            />
          </Grid>
          <Grid size={{ xs: 12, sm: 6, lg: 3 }}>
            <StatCard
              label="Pending payments" value={moneyShort(m.pendingPayments)}
              hint="Across all unpaid invoices"
              tone={m.pendingPayments > 0 ? 'error' : 'default'}
              icon={<PaymentsIcon fontSize="small" />}
              onClick={() => can('manageInvoices') ? navigate('/invoices') : undefined}
            />
          </Grid>
          <Grid size={{ xs: 12, sm: 6, lg: 3 }}>
            <StatCard
              label="Estimated profit" value={moneyShort(m.estimatedProfitThisMonth)}
              hint={`After ${moneyShort(m.partsCostThisMonth)} parts and ${moneyShort(m.expensesThisMonth)} expenses`}
              tone={m.estimatedProfitThisMonth >= 0 ? 'success' : 'error'}
              icon={<SavingsIcon fontSize="small" />}
            />
          </Grid>
        </Grid>
      )}

      <Grid container spacing={2}>
        {/* --- revenue trend ------------------------------------------- */}
        {showMoney && (
          <Grid size={{ xs: 12, lg: 8 }}>
            <SectionCard
              title="Last 14 days"
              subtitle="What was billed, what came in and what went out"
            >
              <Box sx={{ height: 272 }}>
                <Line
                  data={trendData}
                  options={{
                    responsive: true,
                    maintainAspectRatio: false,
                    interaction: { mode: 'index', intersect: false },
                    plugins: {
                      legend: {
                        position: 'top', align: 'end',
                        labels: { color: TICK, boxWidth: 10, usePointStyle: true, padding: 14 },
                      },
                      tooltip: {
                        callbacks: {
                          label: (ctx) => `${ctx.dataset.label}: ${money(ctx.parsed.y)}`,
                        },
                      },
                    },
                    scales: {
                      x: { grid: { color: GRID }, ticks: { color: TICK, font: { size: 10 } } },
                      y: {
                        grid: { color: GRID },
                        ticks: {
                          color: TICK, font: { size: 10 },
                          callback: (v) => moneyShort(Number(v)),
                        },
                      },
                    },
                  }}
                />
              </Box>
            </SectionCard>
          </Grid>
        )}

        {/* --- jobs by status ----------------------------------------- */}
        <Grid size={{ xs: 12, lg: showMoney ? 4 : 6 }}>
          <SectionCard title="Work in the bay" subtitle="Active job cards by status">
            {activeStatuses.length === 0 ? (
              <EmptyState title="The bay is clear" description="No active job cards right now." />
            ) : (
              <Box sx={{ height: 272, display: 'flex', alignItems: 'center' }}>
                <Doughnut
                  data={statusData}
                  options={{
                    responsive: true,
                    maintainAspectRatio: false,
                    cutout: '58%',
                    plugins: {
                      legend: {
                        position: 'right',
                        labels: {
                          color: TICK, boxWidth: 10, usePointStyle: true,
                          padding: 10, font: { size: 11 },
                        },
                      },
                    },
                  }}
                />
              </Box>
            )}
          </SectionCard>
        </Grid>

        {/* --- month at a glance -------------------------------------- */}
        {showMoney && (
          <Grid size={{ xs: 12, lg: 6 }}>
            <SectionCard title="This month" subtitle="Money in and money out">
              <Box sx={{ height: 250 }}>
                <Bar
                  data={monthBars}
                  options={{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                      legend: { display: false },
                      tooltip: { callbacks: { label: (ctx) => money(ctx.parsed.y) } },
                    },
                    scales: {
                      x: { grid: { display: false }, ticks: { color: TICK, font: { size: 10 } } },
                      y: {
                        grid: { color: GRID },
                        ticks: {
                          color: TICK, font: { size: 10 },
                          callback: (v) => moneyShort(Number(v)),
                        },
                      },
                    },
                  }}
                />
              </Box>
            </SectionCard>
          </Grid>
        )}

        {/* --- delayed jobs ------------------------------------------- */}
        <Grid size={{ xs: 12, lg: 6 }}>
          <SectionCard
            title="Needs attention"
            subtitle={counters.delayedJobs > 0
              ? `${counters.delayedJobs} job(s) past the promised date`
              : 'Nothing overdue'}
            dense
            actions={
              <Button size="small" onClick={() => navigate('/job-cards')}>All jobs</Button>
            }
          >
            {snapshot.delayedJobs.length === 0 ? (
              <EmptyState
                title="Everything is on time"
                description="No job card has passed its promised delivery date."
              />
            ) : (
              <List disablePadding sx={{ maxHeight: 250, overflowY: 'auto' }}>
                {snapshot.delayedJobs.map((j) => (
                  <ListItemButton
                    key={j.jobCard.id}
                    onClick={() => navigate(`/job-cards/${j.jobCard.id}`)}
                  >
                    <ListItemText
                      primary={
                        <Stack direction="row" spacing={1} alignItems="center">
                          <Typography variant="body2" fontWeight={700}>
                            {j.jobCard.jobNumber}
                          </Typography>
                          <Typography variant="body2" color="text.secondary">
                            {j.registrationNo}
                          </Typography>
                          <StatusChip status={j.jobCard.status} />
                        </Stack>
                      }
                      secondary={`${j.customerName} - promised ${formatDate(j.jobCard.promisedDate)}`}
                      slotProps={{ secondary: { variant: 'caption' } }}
                    />
                    <Chip label="Overdue" color="error" size="small"
                          sx={{ height: 20, fontSize: '0.65rem' }} />
                  </ListItemButton>
                ))}
              </List>
            )}
          </SectionCard>
        </Grid>

        {/* --- today's bookings --------------------------------------- */}
        <Grid size={{ xs: 12, lg: 6 }}>
          <SectionCard
            title="Today's bookings"
            subtitle={`${snapshot.todaysBookings.length} appointment(s)`}
            dense
            actions={
              can('manageJobCards')
                ? <Button size="small" onClick={() => navigate('/bookings')}>Diary</Button>
                : undefined
            }
          >
            {snapshot.todaysBookings.length === 0 ? (
              <EmptyState
                title="No appointments today"
                description="Enquiries booked for today will appear here."
              />
            ) : (
              <List disablePadding sx={{ maxHeight: 250, overflowY: 'auto' }}>
                {snapshot.todaysBookings.map((b) => (
                  <ListItemButton key={b.id} onClick={() => navigate('/bookings')}>
                    <ListItemText
                      primary={
                        <Stack direction="row" spacing={1} alignItems="center">
                          <Typography variant="body2" fontWeight={600}>{b.customerName}</Typography>
                          <StatusChip status={b.status} />
                        </Stack>
                      }
                      secondary={[b.preferredSlot, b.vehicleInfo, b.serviceInterest]
                        .filter(Boolean).join(' - ')}
                      slotProps={{ secondary: { variant: 'caption' } }}
                    />
                  </ListItemButton>
                ))}
              </List>
            )}
          </SectionCard>
        </Grid>

        {/* --- low stock ---------------------------------------------- */}
        {can('manageInventory') && (
          <Grid size={{ xs: 12, lg: 6 }}>
            <SectionCard
              title="Low stock"
              subtitle={`${snapshot.lowStock.length} item(s) at or below the reorder level`}
              dense
              actions={
                <Button size="small" onClick={() => navigate('/inventory')}>Inventory</Button>
              }
            >
              {snapshot.lowStock.length === 0 ? (
                <EmptyState
                  title="Stock levels are healthy"
                  description="Nothing has fallen to its reorder level."
                />
              ) : (
                <List disablePadding sx={{ maxHeight: 250, overflowY: 'auto' }}>
                  {snapshot.lowStock.map((p) => (
                    <ListItemButton key={p.id} onClick={() => navigate('/inventory')}>
                      <ListItemText
                        primary={<Typography variant="body2" fontWeight={600}>{p.name}</Typography>}
                        secondary={`${p.sku} - ${quantity(p.stockQuantity)} ${p.unit} left, reorder at ${quantity(p.reorderLevel)}`}
                        slotProps={{ secondary: { variant: 'caption' } }}
                      />
                      <Chip
                        label={Number(p.stockQuantity) <= 0 ? 'Out' : 'Low'}
                        color={Number(p.stockQuantity) <= 0 ? 'error' : 'warning'}
                        size="small" sx={{ height: 20, fontSize: '0.65rem' }}
                      />
                    </ListItemButton>
                  ))}
                </List>
              )}
            </SectionCard>
          </Grid>
        )}

        {/* --- recent activity ---------------------------------------- */}
        <Grid size={{ xs: 12, lg: 6 }}>
          <SectionCard title="Recent activity" subtitle="What has happened in the workshop" dense>
            {snapshot.recentActivity.length === 0 ? (
              <EmptyState title="Nothing recorded yet" />
            ) : (
              <List disablePadding sx={{ maxHeight: 250, overflowY: 'auto' }}>
                {snapshot.recentActivity.map((a) => (
                  <Box key={a.id}>
                    <Box sx={{ px: 2, py: 1.1 }}>
                      <Stack direction="row" spacing={1} alignItems="center">
                        <Typography variant="caption" sx={{ fontWeight: 700 }}>
                          {a.action.replace(/_/g, ' ').toLowerCase()}
                        </Typography>
                        <Typography variant="caption" color="text.disabled">
                          {formatDateTime(a.createdAt)}
                        </Typography>
                      </Stack>
                      <Typography variant="caption" color="text.secondary" display="block" noWrap>
                        {a.details ?? a.entityType}
                      </Typography>
                    </Box>
                    <Divider />
                  </Box>
                ))}
              </List>
            )}
          </SectionCard>
        </Grid>
      </Grid>
    </Box>
  )
}
