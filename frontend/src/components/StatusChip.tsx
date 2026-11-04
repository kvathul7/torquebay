import { Chip } from '@mui/material'
import { prettyEnum } from '../util/format'

type ChipColor = 'default' | 'primary' | 'secondary' | 'success' | 'warning' | 'error' | 'info'

const COLORS: Record<string, ChipColor> = {
  // Job cards
  BOOKED: 'default',
  VEHICLE_RECEIVED: 'info',
  IN_PROGRESS: 'primary',
  WAITING_FOR_PARTS: 'warning',
  QUALITY_CHECK: 'secondary',
  READY_FOR_DELIVERY: 'success',
  DELIVERED: 'success',
  CANCELLED: 'error',
  // Quotations
  DRAFT: 'default',
  SENT: 'info',
  APPROVED: 'success',
  REJECTED: 'error',
  CONVERTED: 'primary',
  EXPIRED: 'warning',
  // Invoices
  UNPAID: 'error',
  PARTIALLY_PAID: 'warning',
  PAID: 'success',
  // Bookings
  NEW: 'info',
  CONTACTED: 'secondary',
  SCHEDULED: 'primary',
  NO_SHOW: 'error',
  // Attendance
  PRESENT: 'success',
  ABSENT: 'error',
  HALF_DAY: 'warning',
  LEAVE: 'info',
  HOLIDAY: 'default',
  // Leave
  PENDING: 'warning',
  // Stock
  OPENING: 'default',
  PURCHASE: 'success',
  CONSUMPTION: 'primary',
  RETURN: 'info',
  DAMAGE: 'error',
  ADJUSTMENT: 'warning',
}

export function StatusChip({ status, size = 'small' }:
  { status?: string | null; size?: 'small' | 'medium' }) {
  if (!status) return null
  return (
    <Chip
      label={prettyEnum(status)}
      size={size}
      color={COLORS[status] ?? 'default'}
      variant={COLORS[status] ? 'filled' : 'outlined'}
      sx={{ fontSize: '0.72rem', height: size === 'small' ? 22 : 28 }}
    />
  )
}
