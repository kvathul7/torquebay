import {
  Alert, Box, Button, Card, CardActionArea, CardContent, Chip, Divider, LinearProgress, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField, Typography,
} from '@mui/material'
import Grid from '@mui/material/Grid2'
import DownloadIcon from '@mui/icons-material/FileDownloadOutlined'
import PrintIcon from '@mui/icons-material/PrintOutlined'
import { useState } from 'react'
import { api, errorMessage, openDocument } from '../api/client'
import type { Report, ReportDescriptor } from '../api/types'
import { useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { SectionCard } from '../components/SectionCard'
import { EmptyState, ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { isoMonthStart, isoToday } from '../util/format'

export function ReportsPage() {
  const [from, setFrom] = useState(isoMonthStart())
  const [to, setTo] = useState(isoToday())
  const [selected, setSelected] = useState<ReportDescriptor | null>(null)
  const [report, setReport] = useState<Report | null>(null)
  const [running, setRunning] = useState(false)
  const [runError, setRunError] = useState('')

  const { items: available, loading, error } = useApiList<ReportDescriptor>('/reports')
  const toast = useToast()

  const run = async (descriptor: ReportDescriptor) => {
    setSelected(descriptor)
    setReport(null)
    setRunError('')
    setRunning(true)
    try {
      const { data } = await api.get<Report>(`/reports/${descriptor.key}`, {
        params: descriptor.needsDateRange ? { from, to } : undefined,
      })
      setReport(data)
    } catch (e) {
      setRunError(errorMessage(e))
    } finally {
      setRunning(false)
    }
  }

  const exportFile = async (format: 'csv' | 'pdf') => {
    if (!selected) return
    const params = selected.needsDateRange ? `?from=${from}&to=${to}` : ''
    try {
      if (format === 'csv') {
        await openDocument(`/reports/${selected.key}/csv${params}`,
          `${selected.key}-${isoToday()}.csv`)
      } else {
        await openDocument(`/reports/${selected.key}/pdf${params}`)
      }
    } catch (e) {
      toast.error(errorMessage(e))
    }
  }

  if (loading) return <LinearProgress />
  if (error) return <ErrorState message={error} />

  const isNumeric = (index: number) => report?.numericColumns?.includes(index) ?? false

  return (
    <Box>
      <PageHeader
        title="Reports"
        subtitle="Every figure in the business, exportable to CSV or PDF"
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
            {selected && (
              <Button variant="outlined" size="small" onClick={() => run(selected)}>
                Re-run
              </Button>
            )}
          </>
        }
      />

      <Grid container spacing={2}>
        <Grid size={{ xs: 12, lg: 4 }}>
          <Stack spacing={1.25}>
            {available.map((d) => (
              <Card
                key={d.key}
                sx={{
                  borderColor: selected?.key === d.key ? 'primary.main' : undefined,
                  bgcolor: selected?.key === d.key ? 'rgba(255,107,26,0.07)' : undefined,
                }}
              >
                <CardActionArea onClick={() => run(d)}>
                  <CardContent sx={{ py: 1.5, px: 2 }}>
                    <Stack direction="row" justifyContent="space-between" alignItems="center">
                      <Typography variant="body2" fontWeight={700}>{d.title}</Typography>
                      {d.needsDateRange && (
                        <Chip label="date range" size="small" variant="outlined"
                              sx={{ height: 18, fontSize: '0.58rem' }} />
                      )}
                    </Stack>
                    <Typography variant="caption" color="text.secondary">
                      {d.description}
                    </Typography>
                  </CardContent>
                </CardActionArea>
              </Card>
            ))}
          </Stack>
        </Grid>

        <Grid size={{ xs: 12, lg: 8 }}>
          {!selected ? (
            <Card>
              <EmptyState
                title="Pick a report"
                description="Choose one from the list. Reports that cover a period use the dates above."
              />
            </Card>
          ) : running ? (
            <Card><Box sx={{ p: 4 }}><LinearProgress /></Box></Card>
          ) : runError ? (
            <Card><ErrorState message={runError} onRetry={() => run(selected)} /></Card>
          ) : report ? (
            <SectionCard
              title={report.title}
              subtitle={report.subtitle}
              actions={
                <>
                  <Button size="small" startIcon={<DownloadIcon />}
                          onClick={() => exportFile('csv')}>
                    CSV
                  </Button>
                  <Button size="small" startIcon={<PrintIcon />}
                          onClick={() => exportFile('pdf')}>
                    PDF
                  </Button>
                </>
              }
            >
              {Object.keys(report.summary ?? {}).length > 0 && (
                <>
                  <Grid container spacing={1.5} sx={{ mb: 2 }}>
                    {Object.entries(report.summary).map(([label, value]) => (
                      <Grid key={label} size={{ xs: 6, sm: 4, md: 3 }}>
                        <Box sx={{
                          px: 1.5, py: 1.25, borderRadius: 2,
                          bgcolor: 'rgba(255,255,255,0.035)',
                        }}>
                          <Typography variant="caption" color="text.secondary"
                                      display="block" noWrap>
                            {label}
                          </Typography>
                          <Typography variant="body2" fontWeight={700} noWrap>
                            {value}
                          </Typography>
                        </Box>
                      </Grid>
                    ))}
                  </Grid>
                  <Divider sx={{ mb: 2 }} />
                </>
              )}

              {report.rows.length === 0 ? (
                <EmptyState
                  title="No data for this period"
                  description="Nothing was recorded between those dates. Try widening the range."
                />
              ) : (
                <Box sx={{ overflowX: 'auto' }}>
                  <Table size="small">
                    <TableHead>
                      <TableRow>
                        {report.headers.map((h, i) => (
                          <TableCell key={h + i} align={isNumeric(i) ? 'right' : 'left'}>
                            {h}
                          </TableCell>
                        ))}
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {report.rows.map((row, rowIndex) => (
                        <TableRow key={rowIndex}>
                          {row.map((cell, i) => (
                            <TableCell key={i} align={isNumeric(i) ? 'right' : 'left'}>
                              {cell}
                            </TableCell>
                          ))}
                        </TableRow>
                      ))}
                      {report.totals && report.totals.length > 0 && (
                        <TableRow sx={{ bgcolor: 'rgba(255,107,26,0.09)' }}>
                          {report.totals.map((cell, i) => (
                            <TableCell key={i} align={isNumeric(i) ? 'right' : 'left'}>
                              <Typography variant="body2" fontWeight={700}>{cell}</Typography>
                            </TableCell>
                          ))}
                        </TableRow>
                      )}
                    </TableBody>
                  </Table>
                </Box>
              )}

              <Alert severity="info" sx={{ mt: 2 }}>
                Figures come straight from your records. CSV opens in Excel; PDF is
                ready to print or send.
              </Alert>
            </SectionCard>
          ) : null}
        </Grid>
      </Grid>
    </Box>
  )
}
