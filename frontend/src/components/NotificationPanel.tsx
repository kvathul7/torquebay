import {
  Box, Divider, Drawer, IconButton, List, ListItemButton, ListItemText, Stack,
  Typography, Chip,
} from '@mui/material'
import CloseIcon from '@mui/icons-material/Close'
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import type { Booking, JobCardSummary, Product } from '../api/types'
import { formatDate, money } from '../util/format'
import { EmptyState } from './EmptyState'
import { useAuth } from '../auth/AuthContext'

interface Alert {
  id: string
  title: string
  detail: string
  severity: 'warning' | 'error' | 'info'
  path: string
}

/**
 * The things that need someone's attention today: overdue jobs, cars ready for
 * collection, parts that have run low, follow-ups that are due and invoices
 * still unpaid. Derived from live data rather than stored notifications.
 */
export function NotificationPanel({ open, onClose, onCountChange }: {
  open: boolean
  onClose: () => void
  onCountChange: (count: number) => void
}) {
  const [alerts, setAlerts] = useState<Alert[]>([])
  const navigate = useNavigate()
  const { can } = useAuth()

  useEffect(() => {
    let cancelled = false

    const load = async () => {
      const found: Alert[] = []
      try {
        const { data: delayed } = await api.get<JobCardSummary[]>('/job-cards/delayed')
        delayed.forEach((j) => found.push({
          id: `delay-${j.jobCard.id}`,
          title: `${j.jobCard.jobNumber} is past its promised date`,
          detail: `${j.registrationNo} - ${j.customerName} - promised ${formatDate(j.jobCard.promisedDate)}`,
          severity: 'error',
          path: `/job-cards/${j.jobCard.id}`,
        }))

        const { data: board } = await api.get<JobCardSummary[]>('/job-cards/board')
        board.filter((j) => j.jobCard.status === 'READY_FOR_DELIVERY').forEach((j) => found.push({
          id: `ready-${j.jobCard.id}`,
          title: `${j.registrationNo} is ready for delivery`,
          detail: `${j.customerName} - ${j.customerPhone}`,
          severity: 'info',
          path: `/job-cards/${j.jobCard.id}`,
        }))
        board.filter((j) => j.jobCard.status === 'WAITING_FOR_PARTS').forEach((j) => found.push({
          id: `parts-${j.jobCard.id}`,
          title: `${j.jobCard.jobNumber} is waiting for parts`,
          detail: `${j.registrationNo} - ${j.vehicleDescription}`,
          severity: 'warning',
          path: `/job-cards/${j.jobCard.id}`,
        }))

        if (can('manageJobCards')) {
          const { data: followUps } = await api.get<Booking[]>('/bookings/follow-ups')
          followUps.forEach((b) => found.push({
            id: `follow-${b.id}`,
            title: `Follow up with ${b.customerName}`,
            detail: `${b.phone} - due ${formatDate(b.followUpDate)}`,
            severity: 'warning',
            path: '/bookings',
          }))
        }

        if (can('manageInventory')) {
          const { data: low } = await api.get<Product[]>('/inventory/low-stock')
          low.forEach((p) => found.push({
            id: `stock-${p.id}`,
            title: `${p.name} is low on stock`,
            detail: `${p.stockQuantity} ${p.unit} left, reorder at ${p.reorderLevel}`,
            severity: 'warning',
            path: '/inventory',
          }))
        }

        if (can('manageInvoices')) {
          const { data: outstanding } = await api.get<{ invoice: { id: number; invoiceNumber: string; balanceDue: number }; customerName: string }[]>('/invoices/outstanding')
          outstanding.slice(0, 10).forEach((i) => found.push({
            id: `due-${i.invoice.id}`,
            title: `${i.invoice.invoiceNumber} is unpaid`,
            detail: `${i.customerName} owes ${money(i.invoice.balanceDue)}`,
            severity: 'info',
            path: `/invoices/${i.invoice.id}`,
          }))
        }
      } catch {
        // An alert panel must never break the application.
      }
      if (!cancelled) {
        setAlerts(found)
        onCountChange(found.length)
      }
    }

    load()
    const timer = window.setInterval(load, 120000)
    return () => { cancelled = true; window.clearInterval(timer) }
  }, [can, onCountChange])

  return (
    <Drawer anchor="right" open={open} onClose={onClose}
            slotProps={{ paper: { sx: { width: { xs: '100%', sm: 420 } } } }}>
      <Stack direction="row" alignItems="center" justifyContent="space-between"
             sx={{ px: 2.5, py: 2 }}>
        <Stack>
          <Typography variant="subtitle1" fontWeight={700}>Needs attention</Typography>
          <Typography variant="caption" color="text.secondary">
            {alerts.length} item{alerts.length === 1 ? '' : 's'}
          </Typography>
        </Stack>
        <IconButton onClick={onClose}><CloseIcon /></IconButton>
      </Stack>
      <Divider />
      <Box sx={{ overflowY: 'auto', flex: 1 }}>
        {alerts.length === 0 ? (
          <EmptyState
            title="Nothing needs attention"
            description="No overdue jobs, no low stock and no follow-ups due. Good day."
          />
        ) : (
          <List disablePadding>
            {alerts.map((a) => (
              <ListItemButton
                key={a.id}
                onClick={() => { navigate(a.path); onClose() }}
                sx={{ alignItems: 'flex-start', py: 1.5 }}
              >
                <ListItemText
                  primary={
                    <Stack direction="row" spacing={1} alignItems="center">
                      <Typography variant="body2" fontWeight={600}>{a.title}</Typography>
                      <Chip
                        label={a.severity === 'error' ? 'Overdue'
                          : a.severity === 'warning' ? 'Action' : 'Info'}
                        size="small"
                        color={a.severity === 'error' ? 'error'
                          : a.severity === 'warning' ? 'warning' : 'info'}
                        sx={{ height: 18, fontSize: '0.6rem' }}
                      />
                    </Stack>
                  }
                  secondary={a.detail}
                  slotProps={{ secondary: { variant: 'caption' } }}
                />
              </ListItemButton>
            ))}
          </List>
        )}
      </Box>
    </Drawer>
  )
}
