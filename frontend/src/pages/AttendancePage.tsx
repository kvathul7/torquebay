import {
  Alert, Box, Button, MenuItem, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField, Typography,
} from '@mui/material'
import Grid from '@mui/material/Grid2'
import { useState } from 'react'
import { api, errorMessage } from '../api/client'
import type { Attendance, AttendanceStatus, Employee } from '../api/types'
import { useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { SectionCard } from '../components/SectionCard'
import { StatCard } from '../components/StatCard'
import { StatusChip } from '../components/StatusChip'
import { FormDialog } from '../components/FormDialog'
import { ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { formatDate, isoToday } from '../util/format'

const STATUSES: AttendanceStatus[] = ['PRESENT', 'HALF_DAY', 'ABSENT', 'LEAVE', 'HOLIDAY']

export function AttendancePage() {
  const [date, setDate] = useState(isoToday())
  const [leaveOpen, setLeaveOpen] = useState(false)
  const [leaveEmployee, setLeaveEmployee] = useState<number | null>(null)
  const [leaveFrom, setLeaveFrom] = useState(isoToday())
  const [leaveTo, setLeaveTo] = useState(isoToday())
  const [leaveReason, setLeaveReason] = useState('')
  const [leaveError, setLeaveError] = useState('')
  const [busy, setBusy] = useState(false)

  const { items: employees, error } = useApiList<Employee>('/employees')
  const { items: marked, reload } = useApiList<Attendance>('/attendance', { date })
  const toast = useToast()

  const statusFor = (employeeId: number) =>
    marked.find((a) => a.employeeId === employeeId)

  const mark = async (employeeId: number, status: AttendanceStatus) => {
    try {
      await api.post('/attendance', { employeeId, attendanceDate: date, status })
      reload()
    } catch (e) {
      toast.error(errorMessage(e))
    }
  }

  const markAll = async (status: AttendanceStatus) => {
    setBusy(true)
    try {
      for (const e of employees) {
        await api.post('/attendance', { employeeId: e.id, attendanceDate: date, status })
      }
      toast.success(`Everyone marked ${status.toLowerCase().replace('_', ' ')}.`)
      reload()
    } catch (e) {
      toast.error(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const requestLeave = async () => {
    setLeaveError('')
    setBusy(true)
    try {
      await api.post('/leaves', {
        employeeId: leaveEmployee,
        fromDate: leaveFrom,
        toDate: leaveTo,
        reason: leaveReason || null,
      })
      toast.success('Leave request recorded. An administrator can approve it under Team.')
      setLeaveOpen(false)
      setLeaveReason('')
    } catch (e) {
      setLeaveError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  if (error) return <ErrorState message={error} />

  const counts = STATUSES.map((s) => ({
    status: s,
    count: marked.filter((a) => a.status === s).length,
  }))
  const unmarked = employees.length - marked.length

  return (
    <Box>
      <PageHeader
        title="Attendance"
        subtitle={`Register for ${formatDate(date)}`}
        actions={
          <>
            <TextField
              type="date" size="small" value={date} sx={{ width: 160 }}
              onChange={(e) => setDate(e.target.value)}
              slotProps={{ inputLabel: { shrink: true }, htmlInput: { max: isoToday() } }}
            />
            <Button variant="outlined" onClick={() => setLeaveOpen(true)}>
              Request leave
            </Button>
            <Button variant="contained" disabled={busy || employees.length === 0}
                    onClick={() => markAll('PRESENT')}>
              Mark all present
            </Button>
          </>
        }
      />

      {employees.length === 0 ? (
        <Alert severity="info">
          No employees have been added yet. Add your staff under Team first.
        </Alert>
      ) : (
        <>
          <Grid container spacing={2} sx={{ mb: 3 }}>
            {counts.map((c) => (
              <Grid key={c.status} size={{ xs: 6, sm: 4, md: 2 }}>
                <StatCard
                  label={c.status.replace('_', ' ')}
                  value={c.count}
                  tone={c.status === 'PRESENT' ? 'success'
                    : c.status === 'ABSENT' ? 'error'
                    : c.status === 'HALF_DAY' ? 'warning' : 'default'}
                />
              </Grid>
            ))}
            <Grid size={{ xs: 6, sm: 4, md: 2 }}>
              <StatCard label="Not marked" value={unmarked}
                        tone={unmarked > 0 ? 'warning' : 'default'} />
            </Grid>
          </Grid>

          <SectionCard
            title="Register"
            subtitle="Tap a status for each person. Re-tapping corrects a mistake."
          >
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Employee</TableCell>
                  <TableCell>Current</TableCell>
                  <TableCell align="right">Mark as</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {employees.map((e) => {
                  const current = statusFor(e.id)
                  return (
                    <TableRow key={e.id}>
                      <TableCell>
                        <Stack>
                          <Typography variant="body2" fontWeight={600}>{e.name}</Typography>
                          <Typography variant="caption" color="text.secondary">
                            {e.employeeCode}{e.designation ? ` - ${e.designation}` : ''}
                          </Typography>
                        </Stack>
                      </TableCell>
                      <TableCell>
                        {current
                          ? <StatusChip status={current.status} />
                          : <Typography variant="caption" color="text.disabled">
                              Not marked
                            </Typography>}
                      </TableCell>
                      <TableCell align="right">
                        <Stack direction="row" spacing={0.5} justifyContent="flex-end"
                               flexWrap="wrap" useFlexGap>
                          {STATUSES.map((s) => (
                            <Button
                              key={s} size="small"
                              variant={current?.status === s ? 'contained' : 'outlined'}
                              color={s === 'PRESENT' ? 'success'
                                : s === 'ABSENT' ? 'error'
                                : s === 'HALF_DAY' ? 'warning' : 'inherit'}
                              onClick={() => mark(e.id, s)}
                              sx={{ minWidth: 0, px: 1, fontSize: '0.7rem' }}
                            >
                              {s === 'HALF_DAY' ? 'Half' : s.charAt(0) + s.slice(1).toLowerCase()}
                            </Button>
                          ))}
                        </Stack>
                      </TableCell>
                    </TableRow>
                  )
                })}
              </TableBody>
            </Table>
          </SectionCard>
        </>
      )}

      <FormDialog
        open={leaveOpen}
        title="Request leave"
        onClose={() => setLeaveOpen(false)}
        onSubmit={requestLeave}
        busy={busy}
        maxWidth="xs"
        submitLabel="Submit request"
        submitDisabled={!leaveEmployee}
      >
        {leaveError && <Alert severity="error">{leaveError}</Alert>}
        <TextField
          select label="Employee" value={leaveEmployee ?? ''} fullWidth required autoFocus
          onChange={(e) => setLeaveEmployee(Number(e.target.value))}
        >
          {employees.map((e) => (
            <MenuItem key={e.id} value={e.id}>{e.name}</MenuItem>
          ))}
        </TextField>
        <TextField
          label="From" type="date" value={leaveFrom} fullWidth
          onChange={(e) => setLeaveFrom(e.target.value)}
          slotProps={{ inputLabel: { shrink: true } }}
        />
        <TextField
          label="To" type="date" value={leaveTo} fullWidth
          onChange={(e) => setLeaveTo(e.target.value)}
          slotProps={{ inputLabel: { shrink: true } }}
        />
        <TextField
          label="Reason" value={leaveReason} fullWidth multiline minRows={2}
          onChange={(e) => setLeaveReason(e.target.value)}
        />
      </FormDialog>
    </Box>
  )
}
