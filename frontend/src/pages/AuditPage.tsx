import { Box, Chip, Stack, TextField, Typography } from '@mui/material'
import { useState } from 'react'
import type { AuditLog } from '../api/types'
import { useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { DataTable, type Column } from '../components/DataTable'
import { SearchField } from '../components/SearchField'
import { ErrorState } from '../components/EmptyState'
import { formatDateTime, isoDaysAgo, isoToday, prettyEnum } from '../util/format'

/** Actions worth colouring, because they touch money or access. */
const SIGNIFICANT = /PAYMENT_DELETED|INVOICE_CANCELLED|INVOICE_DELETED|DATABASE_RESTORED|PASSWORD_RESET|USER_DELETED|LOGIN_FAILED|LOGIN_BLOCKED/

export function AuditPage() {
  const [from, setFrom] = useState(isoDaysAgo(30))
  const [to, setTo] = useState(isoToday())
  const [query, setQuery] = useState('')

  const { items, loading, error, reload } = useApiList<AuditLog>('/audit', { from, to })

  const filtered = items.filter((a) => {
    const term = query.trim().toLowerCase()
    if (!term) return true
    return a.action.toLowerCase().includes(term)
      || (a.username ?? '').toLowerCase().includes(term)
      || (a.details ?? '').toLowerCase().includes(term)
      || (a.entityType ?? '').toLowerCase().includes(term)
  })

  const columns: Column<AuditLog>[] = [
    { key: 'when', label: 'When', value: (a) => a.createdAt,
      render: (a) => (
        <Typography variant="body2" sx={{ whiteSpace: 'nowrap' }}>
          {formatDateTime(a.createdAt)}
        </Typography>
      ) },
    { key: 'user', label: 'User', value: (a) => a.username ?? '',
      render: (a) => a.username ?? 'system' },
    { key: 'action', label: 'Action', value: (a) => a.action,
      render: (a) => (
        <Chip
          label={prettyEnum(a.action)}
          size="small"
          color={SIGNIFICANT.test(a.action) ? 'error' : 'default'}
          variant={SIGNIFICANT.test(a.action) ? 'filled' : 'outlined'}
          sx={{ height: 20, fontSize: '0.64rem' }}
        />
      ) },
    { key: 'entity', label: 'Record', value: (a) => a.entityType ?? '',
      render: (a) => (
        <Typography variant="caption" color="text.secondary">
          {a.entityType ?? '-'}{a.entityId ? ` #${a.entityId}` : ''}
        </Typography>
      ) },
    { key: 'details', label: 'Details', value: (a) => a.details ?? '', sortable: false,
      render: (a) => (
        <Typography variant="body2" color="text.secondary">{a.details ?? '-'}</Typography>
      ) },
  ]

  if (error) return <ErrorState message={error} onRetry={reload} />

  return (
    <Box>
      <PageHeader
        title="Audit log"
        subtitle="A permanent record of who did what, especially around money"
        actions={
          <>
            <TextField
              label="From" type="date" size="small" value={from} sx={{ width: 150 }}
              onChange={(e) => setFrom(e.target.value)}
              slotProps={{ inputLabel: { shrink: true } }}
            />
            <TextField
              label="To" type="date" size="small" value={to} sx={{ width: 150 }}
              onChange={(e) => setTo(e.target.value)}
              slotProps={{ inputLabel: { shrink: true } }}
            />
            <SearchField value={query} onChange={setQuery}
                         placeholder="User, action or detail" />
          </>
        }
      />

      <DataTable
        columns={columns} rows={filtered} loading={loading}
        getRowKey={(a) => a.id}
        initialSort={{ key: 'when', direction: 'desc' }}
        rowsPerPageOptions={[50, 100, 250]}
        emptyTitle="Nothing recorded in this period"
        emptyDescription="Widen the dates. Deleted payments, cancelled invoices, password resets and failed sign-ins all appear here."
      />

      <Stack sx={{ mt: 2 }}>
        <Typography variant="caption" color="text.secondary">
          Entries are never edited or removed by the application, including when the
          record they describe is deleted.
        </Typography>
      </Stack>
    </Box>
  )
}
