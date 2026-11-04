"""Generates the reports, marketing, settings, users, audit and backup pages."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent / "frontend"

FILES = {}

FILES["src/pages/ReportsPage.tsx"] = '''import {
  Alert, Box, Button, Card, CardActionArea, CardContent, Chip, Divider, Grid,
  LinearProgress, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField,
  Typography,
} from '@mui/material'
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
'''

FILES["src/pages/MarketingPage.tsx"] = '''import {
  Alert, Autocomplete, Box, Button, Card, CardMedia, Chip, Divider, Grid, IconButton,
  MenuItem, Stack, Tab, Tabs, TextField, Tooltip, Typography,
} from '@mui/material'
import ContentCopyIcon from '@mui/icons-material/ContentCopyOutlined'
import AddIcon from '@mui/icons-material/Add'
import DeleteIcon from '@mui/icons-material/DeleteOutline'
import CheckIcon from '@mui/icons-material/CheckCircleOutline'
import { useEffect, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { api, errorMessage } from '../api/client'
import type {
  ContentCalendarEntry, GalleryItem, GeneratedCopy, JobCardSummary, MarketingTemplate,
  QuotationSummary, TemplateType,
} from '../api/types'
import { useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { SectionCard } from '../components/SectionCard'
import { FormDialog } from '../components/FormDialog'
import { EmptyState, ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { formatDate, isoToday } from '../util/format'

const TEMPLATE_TYPES: { value: TemplateType; label: string }[] = [
  { value: 'INSTAGRAM_CAPTION', label: 'Instagram caption' },
  { value: 'WHATSAPP_QUOTE', label: 'WhatsApp quotation' },
  { value: 'WHATSAPP_STATUS', label: 'WhatsApp job update' },
  { value: 'REVIEW_REQUEST', label: 'Review request' },
  { value: 'FOLLOW_UP', label: 'Follow up' },
]

export function MarketingPage() {
  const location = useLocation()
  const navState = location.state as { jobCardId?: number; quotationId?: number } | null

  const [tab, setTab] = useState(0)
  const [jobCardId, setJobCardId] = useState<number | null>(navState?.jobCardId ?? null)
  const [quotationId, setQuotationId] = useState<number | null>(navState?.quotationId ?? null)
  const [templateType, setTemplateType] = useState<TemplateType>('INSTAGRAM_CAPTION')
  const [copies, setCopies] = useState<GeneratedCopy[]>([])
  const [generating, setGenerating] = useState(false)
  const [genError, setGenError] = useState('')

  const [templateOpen, setTemplateOpen] = useState(false)
  const [editingTemplate, setEditingTemplate] = useState<MarketingTemplate | null>(null)
  const [templateForm, setTemplateForm] =
    useState({ name: '', templateType: 'INSTAGRAM_CAPTION' as TemplateType, body: '' })
  const [busy, setBusy] = useState(false)

  const [calendarOpen, setCalendarOpen] = useState(false)
  const [calendarForm, setCalendarForm] = useState({
    scheduledDate: isoToday(), channel: 'Instagram', title: '', content: '',
  })

  const { items: jobs } = useApiList<JobCardSummary>('/job-cards')
  const { items: quotes } = useApiList<QuotationSummary>('/quotations')
  const { items: templates, reload: reloadTemplates, error } =
    useApiList<MarketingTemplate>('/marketing/templates')
  const { items: placeholders } = useApiList<string>('/marketing/placeholders')
  const { items: gallery } = useApiList<GalleryItem>('/marketing/gallery', undefined, tab === 2)
  const { items: calendar, reload: reloadCalendar } =
    useApiList<ContentCalendarEntry>('/marketing/calendar', undefined, tab === 3)
  const { items: channels } = useApiList<string>('/marketing/channels')
  const toast = useToast()

  const generateForJob = async (id: number, type: TemplateType) => {
    setGenError('')
    setGenerating(true)
    try {
      const { data } = await api.get<GeneratedCopy[]>(`/marketing/generate/job/${id}`,
        { params: { type } })
      setCopies(data)
    } catch (e) {
      setGenError(errorMessage(e))
    } finally {
      setGenerating(false)
    }
  }

  const generateForQuotation = async (id: number) => {
    setGenError('')
    setGenerating(true)
    try {
      const { data } = await api.get<GeneratedCopy[]>(`/marketing/generate/quotation/${id}`)
      setCopies(data)
    } catch (e) {
      setGenError(errorMessage(e))
    } finally {
      setGenerating(false)
    }
  }

  // Arriving from a job card or quotation generates straight away.
  useEffect(() => {
    if (navState?.quotationId) {
      setTab(1)
      generateForQuotation(navState.quotationId)
    } else if (navState?.jobCardId) {
      setTab(0)
      generateForJob(navState.jobCardId, 'INSTAGRAM_CAPTION')
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const copy = async (text: string) => {
    try {
      await navigator.clipboard.writeText(text)
      toast.success('Copied. Paste it into Instagram or WhatsApp.')
    } catch {
      toast.warn('Could not reach the clipboard. Select the text and copy it manually.')
    }
  }

  const openTemplate = (t?: MarketingTemplate) => {
    setEditingTemplate(t ?? null)
    setTemplateForm(t
      ? { name: t.name, templateType: t.templateType, body: t.body }
      : { name: '', templateType: 'INSTAGRAM_CAPTION', body: '' })
    setTemplateOpen(true)
  }

  const saveTemplate = async () => {
    setBusy(true)
    try {
      if (editingTemplate) {
        await api.put(`/marketing/templates/${editingTemplate.id}`, templateForm)
        toast.success('Template updated.')
      } else {
        await api.post('/marketing/templates', templateForm)
        toast.success('Template saved.')
      }
      setTemplateOpen(false)
      reloadTemplates()
    } catch (e) {
      toast.error(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const deleteTemplate = async (id: number) => {
    try {
      await api.delete(`/marketing/templates/${id}`)
      toast.success('Template removed.')
      reloadTemplates()
    } catch (e) {
      toast.error(errorMessage(e))
    }
  }

  const saveCalendar = async () => {
    setBusy(true)
    try {
      await api.post('/marketing/calendar', { ...calendarForm, jobCardId })
      toast.success('Post scheduled.')
      setCalendarOpen(false)
      setCalendarForm({ scheduledDate: isoToday(), channel: 'Instagram', title: '', content: '' })
      reloadCalendar()
    } catch (e) {
      toast.error(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const togglePosted = async (entry: ContentCalendarEntry) => {
    try {
      await api.post(`/marketing/calendar/${entry.id}/posted`, { posted: !entry.posted })
      reloadCalendar()
    } catch (e) {
      toast.error(errorMessage(e))
    }
  }

  if (error) return <ErrorState message={error} onRetry={reloadTemplates} />

  const CopyCards = () => (
    <Stack spacing={2}>
      {genError && <Alert severity="error">{genError}</Alert>}
      {generating && <Alert severity="info">Generating from your job data...</Alert>}
      {!generating && copies.length === 0 && (
        <EmptyState
          title="Nothing generated yet"
          description="Pick a job card or a quotation above. The text is built locally from your own records, with no internet connection required."
        />
      )}
      {copies.map((c, index) => (
        <Card key={index}>
          <Box sx={{ px: 2, py: 1.5 }}>
            <Stack direction="row" justifyContent="space-between" alignItems="center">
              <Stack direction="row" spacing={1} alignItems="center">
                <Typography variant="subtitle2">{c.templateName}</Typography>
                <Chip
                  label={TEMPLATE_TYPES.find((t) => t.value === c.type)?.label ?? c.type}
                  size="small" sx={{ height: 19, fontSize: '0.62rem' }}
                />
              </Stack>
              <Button size="small" startIcon={<ContentCopyIcon />} onClick={() => copy(c.text)}>
                Copy
              </Button>
            </Stack>
          </Box>
          <Divider />
          <Box sx={{ px: 2, py: 2 }}>
            <Typography
              variant="body2"
              sx={{ whiteSpace: 'pre-wrap', fontFamily: 'Segoe UI, system-ui', lineHeight: 1.65 }}
            >
              {c.text}
            </Typography>
          </Box>
        </Card>
      ))}
    </Stack>
  )

  return (
    <Box>
      <PageHeader
        title="Marketing assistant"
        subtitle="Captions, messages and a project gallery, all built from your own job data"
      />

      <Alert severity="info" sx={{ mb: 2 }}>
        Everything here runs on this PC from local templates. No paid AI service is
        used and no internet connection is needed.
      </Alert>

      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2 }}>
        <Tab label="Instagram captions" />
        <Tab label="WhatsApp messages" />
        <Tab label="Project gallery" />
        <Tab label="Content calendar" />
        <Tab label="Templates" />
      </Tabs>

      {tab === 0 && (
        <Grid container spacing={2}>
          <Grid size={{ xs: 12, lg: 5 }}>
            <SectionCard title="Pick a finished job">
              <Stack spacing={2}>
                <Autocomplete
                  options={jobs}
                  getOptionLabel={(j) =>
                    `${j.jobCard.jobNumber}  -  ${j.registrationNo}  -  ${j.vehicleDescription}`}
                  value={jobs.find((j) => j.jobCard.id === jobCardId) ?? null}
                  onChange={(_, value) => {
                    setJobCardId(value?.jobCard.id ?? null)
                    if (value) generateForJob(value.jobCard.id, templateType)
                  }}
                  renderInput={(params) => <TextField {...params} label="Job card" autoFocus />}
                />
                <TextField
                  select label="Kind of copy" value={templateType} fullWidth
                  onChange={(e) => {
                    const next = e.target.value as TemplateType
                    setTemplateType(next)
                    if (jobCardId) generateForJob(jobCardId, next)
                  }}
                >
                  {TEMPLATE_TYPES.map((t) => (
                    <MenuItem key={t.value} value={t.value}>{t.label}</MenuItem>
                  ))}
                </TextField>
                <Button
                  variant="contained" disabled={!jobCardId || generating}
                  onClick={() => jobCardId && generateForJob(jobCardId, templateType)}
                >
                  Generate
                </Button>
                <Divider />
                <Typography variant="caption" color="text.secondary">
                  Captions pull the brand, model, colour, services and turnaround straight
                  from the job card, then add the hashtags from the template.
                </Typography>
              </Stack>
            </SectionCard>
          </Grid>
          <Grid size={{ xs: 12, lg: 7 }}><CopyCards /></Grid>
        </Grid>
      )}

      {tab === 1 && (
        <Grid container spacing={2}>
          <Grid size={{ xs: 12, lg: 5 }}>
            <SectionCard title="Send a quotation on WhatsApp">
              <Stack spacing={2}>
                <Autocomplete
                  options={quotes}
                  getOptionLabel={(q) =>
                    `${q.quotation.quotationNumber}  -  ${q.customerName}`}
                  value={quotes.find((q) => q.quotation.id === quotationId) ?? null}
                  onChange={(_, value) => {
                    setQuotationId(value?.quotation.id ?? null)
                    if (value) generateForQuotation(value.quotation.id)
                  }}
                  renderInput={(params) => <TextField {...params} label="Quotation" autoFocus />}
                />
                <Button
                  variant="contained" disabled={!quotationId || generating}
                  onClick={() => quotationId && generateForQuotation(quotationId)}
                >
                  Generate message
                </Button>
                <Divider />
                <Typography variant="caption" color="text.secondary">
                  Every line, the discount and the total are filled in from the quotation,
                  so the figures always match the printed document.
                </Typography>
              </Stack>
            </SectionCard>
          </Grid>
          <Grid size={{ xs: 12, lg: 7 }}><CopyCards /></Grid>
        </Grid>
      )}

      {tab === 2 && (
        <SectionCard
          title="Before and after gallery"
          subtitle={`${gallery.length} project(s) with photographs`}
        >
          {gallery.length === 0 ? (
            <EmptyState
              title="No photographed projects yet"
              description="Attach before and after photographs to a job card and the pairs show up here, ready to post."
            />
          ) : (
            <Stack spacing={3} divider={<Divider />}>
              {gallery.map((g) => (
                <Box key={g.jobCardId}>
                  <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1 }}>
                    <Typography variant="subtitle2">{g.vehicle}</Typography>
                    <Chip label={g.jobNumber} size="small" sx={{ height: 19 }} />
                    {g.deliveredOn && (
                      <Typography variant="caption" color="text.secondary">
                        delivered {formatDate(g.deliveredOn)}
                      </Typography>
                    )}
                  </Stack>
                  {g.services && (
                    <Typography variant="caption" color="text.secondary"
                                display="block" sx={{ mb: 1 }}>
                      {g.services}
                    </Typography>
                  )}
                  <Grid container spacing={1}>
                    {[...g.before.map((p) => ({ p, label: 'Before' })),
                      ...g.after.map((p) => ({ p, label: 'After' }))].map(({ p, label }) => (
                      <Grid key={p.id} size={{ xs: 6, sm: 4, md: 3, lg: 2 }}>
                        <Card>
                          <CardMedia
                            component="img" height={110}
                            image={`/api/job-cards/photos/${p.id}/file`}
                            alt={label}
                            sx={{ objectFit: 'cover', cursor: 'pointer' }}
                            onClick={() =>
                              window.open(`/api/job-cards/photos/${p.id}/file`, '_blank')}
                          />
                          <Box sx={{ px: 1, py: 0.5 }}>
                            <Chip
                              label={label} size="small"
                              color={label === 'After' ? 'primary' : 'default'}
                              sx={{ height: 17, fontSize: '0.58rem' }}
                            />
                          </Box>
                        </Card>
                      </Grid>
                    ))}
                  </Grid>
                  <Button
                    size="small" sx={{ mt: 1 }}
                    onClick={() => { setTab(0); setJobCardId(g.jobCardId);
                                     generateForJob(g.jobCardId, 'INSTAGRAM_CAPTION') }}
                  >
                    Write a caption for this
                  </Button>
                </Box>
              ))}
            </Stack>
          )}
        </SectionCard>
      )}

      {tab === 3 && (
        <SectionCard
          title="Content calendar"
          subtitle={`${calendar.length} planned post(s)`}
          actions={
            <Button size="small" variant="contained" startIcon={<AddIcon />}
                    onClick={() => setCalendarOpen(true)}>
              Schedule a post
            </Button>
          }
        >
          {calendar.length === 0 ? (
            <EmptyState
              title="Nothing scheduled"
              description="Plan your posts a week ahead so the page keeps moving even on busy days."
            />
          ) : (
            <Stack spacing={1.25} divider={<Divider />}>
              {calendar.map((entry) => (
                <Stack key={entry.id} direction="row" spacing={2} alignItems="flex-start">
                  <Box sx={{ minWidth: 92 }}>
                    <Typography variant="body2" fontWeight={700}>
                      {formatDate(entry.scheduledDate)}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      {entry.channel}
                    </Typography>
                  </Box>
                  <Box sx={{ flex: 1, minWidth: 0 }}>
                    <Typography variant="body2" fontWeight={600}>{entry.title}</Typography>
                    {entry.content && (
                      <Typography variant="caption" color="text.secondary"
                                  sx={{ display: 'block', whiteSpace: 'pre-wrap' }}>
                        {entry.content.slice(0, 220)}
                        {entry.content.length > 220 ? '...' : ''}
                      </Typography>
                    )}
                  </Box>
                  <Stack direction="row" spacing={0.5}>
                    <Tooltip title={entry.posted ? 'Mark as not posted' : 'Mark as posted'}>
                      <IconButton
                        size="small" color={entry.posted ? 'success' : 'default'}
                        onClick={() => togglePosted(entry)}
                      >
                        <CheckIcon fontSize="small" />
                      </IconButton>
                    </Tooltip>
                    <Tooltip title="Remove">
                      <IconButton
                        size="small" color="error"
                        onClick={async () => {
                          await api.delete(`/marketing/calendar/${entry.id}`)
                          reloadCalendar()
                        }}
                      >
                        <DeleteIcon fontSize="small" />
                      </IconButton>
                    </Tooltip>
                  </Stack>
                </Stack>
              ))}
            </Stack>
          )}
        </SectionCard>
      )}

      {tab === 4 && (
        <SectionCard
          title="Templates"
          subtitle="Edit the wording once and every generated message follows it"
          actions={
            <Button size="small" variant="contained" startIcon={<AddIcon />}
                    onClick={() => openTemplate()}>
              New template
            </Button>
          }
        >
          <Alert severity="info" sx={{ mb: 2 }}>
            Placeholders available: {placeholders.join('  ')}
          </Alert>
          <Stack spacing={1.5} divider={<Divider />}>
            {templates.map((t) => (
              <Box key={t.id}>
                <Stack direction="row" justifyContent="space-between" alignItems="center">
                  <Stack direction="row" spacing={1} alignItems="center">
                    <Typography variant="body2" fontWeight={700}>{t.name}</Typography>
                    <Chip
                      label={TEMPLATE_TYPES.find((x) => x.value === t.templateType)?.label
                        ?? t.templateType}
                      size="small" sx={{ height: 19, fontSize: '0.62rem' }}
                    />
                    {t.builtIn && (
                      <Chip label="built in" size="small" variant="outlined"
                            sx={{ height: 19, fontSize: '0.58rem' }} />
                    )}
                  </Stack>
                  <Stack direction="row" spacing={0.5}>
                    <Button size="small" onClick={() => openTemplate(t)}>Edit</Button>
                    <IconButton size="small" color="error" onClick={() => deleteTemplate(t.id)}>
                      <DeleteIcon fontSize="small" />
                    </IconButton>
                  </Stack>
                </Stack>
                <Typography
                  variant="caption" color="text.secondary"
                  sx={{ whiteSpace: 'pre-wrap', display: 'block', mt: 0.5 }}
                >
                  {t.body}
                </Typography>
              </Box>
            ))}
          </Stack>
        </SectionCard>
      )}

      <FormDialog
        open={templateOpen}
        title={editingTemplate ? `Edit ${editingTemplate.name}` : 'New template'}
        onClose={() => setTemplateOpen(false)}
        onSubmit={saveTemplate}
        busy={busy}
        maxWidth="md"
        submitDisabled={!templateForm.name.trim() || !templateForm.body.trim()}
      >
        <TextField
          label="Template name" value={templateForm.name} required autoFocus fullWidth
          onChange={(e) => setTemplateForm({ ...templateForm, name: e.target.value })}
        />
        <TextField
          select label="Kind" value={templateForm.templateType} fullWidth
          onChange={(e) =>
            setTemplateForm({ ...templateForm, templateType: e.target.value as TemplateType })}
        >
          {TEMPLATE_TYPES.map((t) => (
            <MenuItem key={t.value} value={t.value}>{t.label}</MenuItem>
          ))}
        </TextField>
        <TextField
          label="Body" value={templateForm.body} required fullWidth multiline minRows={9}
          onChange={(e) => setTemplateForm({ ...templateForm, body: e.target.value })}
          helperText="Use placeholders in double braces. Anything unknown is removed rather than printed."
        />
        <Alert severity="info">
          Available: {placeholders.join('  ')}
        </Alert>
      </FormDialog>

      <FormDialog
        open={calendarOpen}
        title="Schedule a post"
        onClose={() => setCalendarOpen(false)}
        onSubmit={saveCalendar}
        busy={busy}
        submitDisabled={!calendarForm.title.trim()}
      >
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            label="Date" type="date" value={calendarForm.scheduledDate} fullWidth
            onChange={(e) =>
              setCalendarForm({ ...calendarForm, scheduledDate: e.target.value })}
            slotProps={{ inputLabel: { shrink: true } }}
          />
          <TextField
            select label="Channel" value={calendarForm.channel} fullWidth
            onChange={(e) => setCalendarForm({ ...calendarForm, channel: e.target.value })}
          >
            {channels.map((c) => <MenuItem key={c} value={c}>{c}</MenuItem>)}
          </TextField>
        </Stack>
        <TextField
          label="Title" value={calendarForm.title} required autoFocus fullWidth
          onChange={(e) => setCalendarForm({ ...calendarForm, title: e.target.value })}
        />
        <TextField
          label="Content" value={calendarForm.content} fullWidth multiline minRows={5}
          onChange={(e) => setCalendarForm({ ...calendarForm, content: e.target.value })}
          helperText="Paste a generated caption here, or write your own."
        />
      </FormDialog>
    </Box>
  )
}
'''

FILES["src/pages/SettingsPage.tsx"] = '''import {
  Alert, Box, Button, Divider, FormControlLabel, Grid, LinearProgress, MenuItem,
  Stack, Switch, Tab, Tabs, TextField, Typography,
} from '@mui/material'
import SaveIcon from '@mui/icons-material/SaveOutlined'
import { useEffect, useState } from 'react'
import { api, errorMessage } from '../api/client'
import { useApiData } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { SectionCard } from '../components/SectionCard'
import { LabelValue } from '../components/LabelValue'
import { ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { useAuth } from '../auth/AuthContext'
import { formatDate } from '../util/format'

const SEQUENCES = [
  { key: 'INVOICE', label: 'Invoices' },
  { key: 'JOB_CARD', label: 'Job cards' },
  { key: 'QUOTATION', label: 'Quotations' },
  { key: 'RECEIPT', label: 'Receipts' },
  { key: 'PURCHASE', label: 'Purchases' },
]

const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June',
                'July', 'August', 'September', 'October', 'November', 'December']

export function SettingsPage() {
  const [tab, setTab] = useState(0)
  const [values, setValues] = useState<Record<string, string>>({})
  const [busy, setBusy] = useState(false)
  const [saveError, setSaveError] = useState('')

  const [seqKey, setSeqKey] = useState('INVOICE')
  const [seqNext, setSeqNext] = useState('')
  const [seqPrefix, setSeqPrefix] = useState('')

  const { data: all, loading, error, reload } = useApiData<Record<string, string>>('/settings')
  const { data: summary, reload: reloadSummary } =
    useApiData<Record<string, unknown>>('/settings/summary')
  const { refreshSettings } = useAuth()
  const toast = useToast()

  useEffect(() => {
    if (all) setValues(all)
  }, [all])

  const set = (key: string) => (value: string) =>
    setValues((v) => ({ ...v, [key]: value }))

  const save = async () => {
    setSaveError('')
    setBusy(true)
    try {
      await api.put('/settings', values)
      toast.success('Settings saved.')
      reload()
      reloadSummary()
      refreshSettings()
    } catch (e) {
      setSaveError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const saveNumbering = async () => {
    setBusy(true)
    try {
      const { data } = await api.post('/settings/numbering', {
        sequenceKey: seqKey,
        nextValue: Number(seqNext),
        prefix: seqPrefix || null,
        padWidth: 4,
      })
      toast.success(`The next ${seqKey.toLowerCase().replace('_', ' ')} will be ${data.nextNumber}.`)
      setSeqNext('')
      reloadSummary()
    } catch (e) {
      toast.error(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  if (loading) return <LinearProgress />
  if (error) return <ErrorState message={error} onRetry={reload} />

  const field = (key: string, label: string, props: Record<string, unknown> = {}) => (
    <TextField
      label={label}
      value={values[key] ?? ''}
      onChange={(e) => set(key)(e.target.value)}
      fullWidth
      {...props}
    />
  )

  const toggle = (key: string, label: string, hint?: string) => (
    <FormControlLabel
      control={
        <Switch
          checked={values[key] === 'true'}
          onChange={(e) => set(key)(String(e.target.checked))}
        />
      }
      label={
        <Stack>
          <Typography variant="body2">{label}</Typography>
          {hint && (
            <Typography variant="caption" color="text.secondary">{hint}</Typography>
          )}
        </Stack>
      }
    />
  )

  return (
    <Box>
      <PageHeader
        title="Settings"
        subtitle="Business details, billing rules and how the application behaves"
        actions={
          <Button variant="contained" startIcon={<SaveIcon />} onClick={save} disabled={busy}>
            {busy ? 'Saving...' : 'Save changes'}
          </Button>
        }
      />

      {saveError && <Alert severity="error" sx={{ mb: 2 }}>{saveError}</Alert>}

      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ mb: 2 }}>
        <Tab label="Business" />
        <Tab label="Billing and tax" />
        <Tab label="Numbering" />
        <Tab label="Backups and theme" />
        <Tab label="About this installation" />
      </Tabs>

      {tab === 0 && (
        <Grid container spacing={2}>
          <Grid size={{ xs: 12, lg: 8 }}>
            <SectionCard title="Business details"
                         subtitle="These appear on every printed document">
              <Stack spacing={2}>
                {field('business.name', 'Business name', { required: true })}
                {field('business.tagline', 'Tagline')}
                {field('business.address', 'Address', { multiline: true, minRows: 2 })}
                <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
                  {field('business.phone', 'Phone')}
                  {field('business.email', 'Email')}
                </Stack>
                {field('business.gstin', 'GSTIN', {
                  helperText: 'Printed on invoices when set.',
                })}
              </Stack>
            </SectionCard>
          </Grid>
          <Grid size={{ xs: 12, lg: 4 }}>
            <SectionCard title="Locale">
              <Stack spacing={2}>
                {field('locale.currencySymbol', 'Currency symbol on printed documents', {
                  helperText:
                    'PDF fonts cannot render the rupee sign, so printed documents use this text. '
                    + 'The screen always shows the real symbol.',
                })}
                <TextField
                  select label="Date format" value={values['locale.dateFormat'] ?? 'DD-MM-YYYY'}
                  onChange={(e) => set('locale.dateFormat')(e.target.value)} fullWidth
                >
                  <MenuItem value="DD-MM-YYYY">DD-MM-YYYY</MenuItem>
                </TextField>
                <TextField
                  select label="Financial year starts"
                  value={values['finance.yearStartMonth'] ?? '4'}
                  onChange={(e) => set('finance.yearStartMonth')(e.target.value)} fullWidth
                  helperText="April is standard in India."
                >
                  {MONTHS.map((m, i) => (
                    <MenuItem key={m} value={String(i + 1)}>{m}</MenuItem>
                  ))}
                </TextField>
              </Stack>
            </SectionCard>
          </Grid>
        </Grid>
      )}

      {tab === 1 && (
        <Grid container spacing={2}>
          <Grid size={{ xs: 12, lg: 6 }}>
            <SectionCard title="Tax">
              <Stack spacing={2}>
                {toggle('tax.enabled', 'Charge tax on quotations and invoices',
                  'Turn this off if you bill without GST.')}
                {field('tax.label', 'What to call it', { helperText: 'Printed as the tax line label.' })}
                {field('tax.defaultPercent', 'Default percentage', { type: 'number' })}
                <Alert severity="info">
                  Tax is always calculated after the discount, which is how Indian GST
                  invoices are drawn up.
                </Alert>
              </Stack>
            </SectionCard>
          </Grid>
          <Grid size={{ xs: 12, lg: 6 }}>
            <SectionCard title="Documents">
              <Stack spacing={2}>
                {field('invoice.prefix', 'Invoice number prefix')}
                {field('invoice.terms', 'Default invoice terms',
                  { multiline: true, minRows: 3 })}
                {field('quotation.validDays', 'Quotations valid for (days)', { type: 'number' })}
                {field('quotation.terms', 'Default quotation terms',
                  { multiline: true, minRows: 3 })}
              </Stack>
            </SectionCard>
          </Grid>
        </Grid>
      )}

      {tab === 2 && (
        <Grid container spacing={2}>
          <Grid size={{ xs: 12, lg: 6 }}>
            <SectionCard
              title="Document numbering"
              subtitle="Align the application with your old paper books"
            >
              <Stack spacing={2}>
                <Alert severity="warning">
                  Set the next number carefully. Numbers are never reused, and lowering
                  this could collide with a document you have already issued.
                </Alert>
                <TextField
                  select label="Document type" value={seqKey} fullWidth
                  onChange={(e) => setSeqKey(e.target.value)}
                >
                  {SEQUENCES.map((s) => (
                    <MenuItem key={s.key} value={s.key}>{s.label}</MenuItem>
                  ))}
                </TextField>
                <TextField
                  label="Next number" value={seqNext} type="number" fullWidth
                  onChange={(e) => setSeqNext(e.target.value)}
                />
                <TextField
                  label="Prefix" value={seqPrefix} fullWidth
                  onChange={(e) => setSeqPrefix(e.target.value.toUpperCase())}
                  helperText="Leave blank to keep the current prefix."
                />
                <Button
                  variant="contained" onClick={saveNumbering}
                  disabled={busy || !(Number(seqNext) >= 1)}
                >
                  Set numbering
                </Button>
              </Stack>
            </SectionCard>
          </Grid>
          <Grid size={{ xs: 12, lg: 6 }}>
            <SectionCard title="Next numbers">
              <Stack spacing={2}>
                <LabelValue label="Next invoice"
                            value={String(summary?.nextInvoiceNumber ?? '-')} mono />
                <LabelValue label="Next job card"
                            value={String(summary?.nextJobNumber ?? '-')} mono />
                <LabelValue label="Next quotation"
                            value={String(summary?.nextQuotationNumber ?? '-')} mono />
                <LabelValue label="Next receipt"
                            value={String(summary?.nextReceiptNumber ?? '-')} mono />
              </Stack>
            </SectionCard>
          </Grid>
        </Grid>
      )}

      {tab === 3 && (
        <Grid container spacing={2}>
          <Grid size={{ xs: 12, lg: 6 }}>
            <SectionCard title="Automatic backups">
              <Stack spacing={2}>
                {toggle('backup.autoEnabled', 'Back up automatically every day',
                  'Runs at 9:30 PM, and catches up if the PC was off.')}
                {field('backup.retentionDays', 'Keep automatic backups for (days)',
                  { type: 'number',
                    helperText: 'Manual backups are never deleted automatically.' })}
                <Divider />
                <LabelValue
                  label="Last backup"
                  value={values['backup.lastRunAt']
                    ? formatDate(values['backup.lastRunAt'])
                    : 'Not yet taken'}
                />
                <Button variant="outlined" href="/backup">Open backup and restore</Button>
              </Stack>
            </SectionCard>
          </Grid>
          <Grid size={{ xs: 12, lg: 6 }}>
            <SectionCard title="Appearance">
              <Stack spacing={2}>
                <TextField
                  select label="Theme" value={values['theme.mode'] ?? 'dark'}
                  onChange={(e) => set('theme.mode')(e.target.value)} fullWidth
                  helperText="The workshop interface is designed for the dark theme."
                >
                  <MenuItem value="dark">Dark (recommended)</MenuItem>
                </TextField>
                {field('theme.accent', 'Accent colour',
                  { helperText: 'Used for primary actions and highlights.' })}
              </Stack>
            </SectionCard>
          </Grid>
        </Grid>
      )}

      {tab === 4 && (
        <Grid container spacing={2}>
          <Grid size={{ xs: 12, lg: 7 }}>
            <SectionCard title="This installation">
              <Stack spacing={2}>
                <LabelValue label="Application" value="TorqueBay 1.0.0" />
                <LabelValue label="Business name"
                            value={String(summary?.businessName ?? '-')} />
                <LabelValue
                  label="Financial year"
                  value={`${formatDate(String(summary?.financialYearStart ?? ''))} to ${formatDate(String(summary?.financialYearEnd ?? ''))}`}
                />
                <Divider />
                <LabelValue
                  label="Where your business data is stored"
                  value={String(summary?.dataDirectory ?? '-')}
                  mono
                />
                <Alert severity="info">
                  Your database, photographs, generated PDFs and backups all live in that
                  folder, which is deliberately outside the installation directory. Updating
                  or reinstalling the application never touches it.
                </Alert>
                <Alert severity="warning">
                  Keep a copy of that folder on a pen drive or in cloud storage. It is the
                  only copy of your business records.
                </Alert>
              </Stack>
            </SectionCard>
          </Grid>
        </Grid>
      )}
    </Box>
  )
}
'''

FILES["src/pages/UsersPage.tsx"] = '''import {
  Alert, Box, Button, Chip, IconButton, MenuItem, Stack, TextField, Tooltip, Typography,
} from '@mui/material'
import AddIcon from '@mui/icons-material/Add'
import EditIcon from '@mui/icons-material/EditOutlined'
import KeyIcon from '@mui/icons-material/VpnKeyOutlined'
import DeleteIcon from '@mui/icons-material/DeleteOutline'
import { useState } from 'react'
import { api, errorMessage } from '../api/client'
import type { AppUser, Role } from '../api/types'
import { useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { DataTable, type Column } from '../components/DataTable'
import { FormDialog } from '../components/FormDialog'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { SectionCard } from '../components/SectionCard'
import { ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { useAuth } from '../auth/AuthContext'
import { formatDateTime } from '../util/format'

interface RoleInfo {
  value: Role
  label: string
  description: string
}

export function UsersPage() {
  const [dialogOpen, setDialogOpen] = useState(false)
  const [editing, setEditing] = useState<AppUser | null>(null)
  const [form, setForm] = useState({
    username: '', fullName: '', password: '', repeat: '',
    role: 'STAFF' as Role, mustChangePassword: true, active: true,
  })
  const [formError, setFormError] = useState('')
  const [busy, setBusy] = useState(false)

  const [resetting, setResetting] = useState<AppUser | null>(null)
  const [newPassword, setNewPassword] = useState('')
  const [resetError, setResetError] = useState('')

  const [deleting, setDeleting] = useState<AppUser | null>(null)

  const { items, loading, error, reload } = useApiList<AppUser>('/users')
  const { items: roles } = useApiList<RoleInfo>('/users/roles')
  const { user: me } = useAuth()
  const toast = useToast()

  const openCreate = () => {
    setEditing(null)
    setForm({
      username: '', fullName: '', password: '', repeat: '',
      role: 'STAFF', mustChangePassword: true, active: true,
    })
    setFormError('')
    setDialogOpen(true)
  }

  const openEdit = (u: AppUser) => {
    setEditing(u)
    setForm({
      username: u.username, fullName: u.fullName, password: '', repeat: '',
      role: u.role, mustChangePassword: u.mustChangePassword, active: u.active,
    })
    setFormError('')
    setDialogOpen(true)
  }

  const save = async () => {
    setFormError('')
    if (!editing && form.password !== form.repeat) {
      setFormError('The two passwords do not match.')
      return
    }
    setBusy(true)
    try {
      if (editing) {
        await api.put(`/users/${editing.id}`, {
          fullName: form.fullName, role: form.role, active: form.active,
        })
        toast.success(`${form.fullName} updated.`)
      } else {
        await api.post('/users', {
          username: form.username, fullName: form.fullName, password: form.password,
          role: form.role, mustChangePassword: form.mustChangePassword,
        })
        toast.success(`${form.fullName} can now sign in.`)
      }
      setDialogOpen(false)
      reload()
    } catch (e) {
      setFormError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const reset = async () => {
    if (!resetting) return
    setResetError('')
    setBusy(true)
    try {
      await api.post(`/users/${resetting.id}/reset-password`, {
        password: newPassword, mustChange: true,
      })
      toast.success(`Password reset. ${resetting.fullName} must change it at next sign-in.`)
      setResetting(null)
      setNewPassword('')
      reload()
    } catch (e) {
      setResetError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const remove = async () => {
    if (!deleting) return
    setBusy(true)
    try {
      await api.delete(`/users/${deleting.id}`)
      toast.success(`${deleting.username} removed.`)
      setDeleting(null)
      reload()
    } catch (e) {
      toast.error(errorMessage(e))
      setDeleting(null)
    } finally {
      setBusy(false)
    }
  }

  const columns: Column<AppUser>[] = [
    { key: 'username', label: 'Username', value: (u) => u.username,
      render: (u) => (
        <Stack direction="row" spacing={1} alignItems="center">
          <Typography variant="body2" fontWeight={600}>{u.username}</Typography>
          {u.id === me?.userId && (
            <Chip label="you" size="small" sx={{ height: 17, fontSize: '0.58rem' }} />
          )}
        </Stack>
      ) },
    { key: 'name', label: 'Name', value: (u) => u.fullName, render: (u) => u.fullName },
    { key: 'role', label: 'Role', value: (u) => u.role,
      render: (u) => (
        <Chip
          label={roles.find((r) => r.value === u.role)?.label ?? u.role}
          size="small"
          color={u.role === 'ADMIN' ? 'primary' : u.role === 'MANAGER' ? 'info' : 'default'}
        />
      ) },
    { key: 'active', label: 'Status', value: (u) => (u.active ? 1 : 0),
      render: (u) => u.active
        ? <Typography variant="caption" color="success.main">Active</Typography>
        : <Typography variant="caption" color="error.main">Deactivated</Typography> },
    { key: 'lastLogin', label: 'Last signed in', value: (u) => u.lastLoginAt ?? '',
      hideBelow: 'md', render: (u) => formatDateTime(u.lastLoginAt) },
    { key: 'mustChange', label: '', sortable: false, hideBelow: 'lg',
      render: (u) => u.mustChangePassword
        ? <Chip label="must change password" size="small" color="warning"
                sx={{ height: 19, fontSize: '0.6rem' }} />
        : null },
    { key: 'actions', label: '', align: 'right', sortable: false, width: 120,
      render: (u) => (
        <Stack direction="row" spacing={0.5} justifyContent="flex-end">
          <Tooltip title="Reset password">
            <IconButton size="small" onClick={() => { setResetting(u); setNewPassword('') }}>
              <KeyIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="Edit">
            <IconButton size="small" onClick={() => openEdit(u)}>
              <EditIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="Delete">
            <IconButton size="small" color="error" disabled={u.id === me?.userId}
                        onClick={() => setDeleting(u)}>
              <DeleteIcon fontSize="small" />
            </IconButton>
          </Tooltip>
        </Stack>
      ) },
  ]

  if (error) return <ErrorState message={error} onRetry={reload} />

  return (
    <Box>
      <PageHeader
        title="Users and roles"
        subtitle="Who can sign in, and what they are allowed to do"
        actions={
          <Button variant="contained" startIcon={<AddIcon />} onClick={openCreate}>
            New user
          </Button>
        }
      />

      <Box sx={{ mb: 3 }}>
        <SectionCard title="What each role can do">
          <Stack spacing={1.5}>
            {roles.map((r) => (
              <Stack key={r.value} direction="row" spacing={2} alignItems="flex-start">
                <Chip
                  label={r.label} size="small"
                  color={r.value === 'ADMIN' ? 'primary'
                    : r.value === 'MANAGER' ? 'info' : 'default'}
                  sx={{ minWidth: 104 }}
                />
                <Typography variant="body2" color="text.secondary">{r.description}</Typography>
              </Stack>
            ))}
          </Stack>
        </SectionCard>
      </Box>

      <DataTable
        columns={columns} rows={items} loading={loading}
        getRowKey={(u) => u.id}
        initialSort={{ key: 'username', direction: 'asc' }}
        emptyTitle="No users"
      />

      <FormDialog
        open={dialogOpen}
        title={editing ? `Edit ${editing.username}` : 'New user'}
        onClose={() => setDialogOpen(false)}
        onSubmit={save}
        busy={busy}
        submitDisabled={editing
          ? !form.fullName.trim()
          : !form.username.trim() || !form.fullName.trim() || form.password.length < 8}
      >
        {formError && <Alert severity="error">{formError}</Alert>}
        {!editing && (
          <TextField
            label="Username" value={form.username} required autoFocus fullWidth
            onChange={(e) => setForm({ ...form, username: e.target.value.toLowerCase() })}
            helperText="Lowercase letters, digits, dot, underscore or hyphen."
          />
        )}
        <TextField
          label="Full name" value={form.fullName} required fullWidth
          onChange={(e) => setForm({ ...form, fullName: e.target.value })}
        />
        <TextField
          select label="Role" value={form.role} fullWidth
          onChange={(e) => setForm({ ...form, role: e.target.value as Role })}
          helperText={roles.find((r) => r.value === form.role)?.description}
        >
          {roles.map((r) => <MenuItem key={r.value} value={r.value}>{r.label}</MenuItem>)}
        </TextField>
        {!editing ? (
          <>
            <TextField
              label="Password" type="password" value={form.password} required fullWidth
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              helperText="At least 8 characters, with a letter and a number."
            />
            <TextField
              label="Repeat password" type="password" value={form.repeat} required fullWidth
              onChange={(e) => setForm({ ...form, repeat: e.target.value })}
              error={Boolean(form.repeat) && form.password !== form.repeat}
            />
            <Alert severity="info">
              The user will be asked to set their own password the first time they sign in.
            </Alert>
          </>
        ) : (
          <TextField
            select label="Account status" value={form.active ? 'true' : 'false'} fullWidth
            onChange={(e) => setForm({ ...form, active: e.target.value === 'true' })}
          >
            <MenuItem value="true">Active</MenuItem>
            <MenuItem value="false">Deactivated (cannot sign in)</MenuItem>
          </TextField>
        )}
      </FormDialog>

      <FormDialog
        open={Boolean(resetting)}
        title={resetting ? `Reset the password for ${resetting.username}` : ''}
        onClose={() => setResetting(null)}
        onSubmit={reset}
        busy={busy}
        maxWidth="xs"
        submitLabel="Reset password"
        submitDisabled={newPassword.length < 8}
      >
        {resetError && <Alert severity="error">{resetError}</Alert>}
        <Alert severity="warning">
          Tell the new password to the user in person. They will be asked to change it
          the next time they sign in.
        </Alert>
        <TextField
          label="New password" type="password" value={newPassword} required autoFocus fullWidth
          onChange={(e) => setNewPassword(e.target.value)}
          helperText="At least 8 characters, with a letter and a number."
        />
      </FormDialog>

      <ConfirmDialog
        open={Boolean(deleting)}
        title="Delete this user?"
        message={deleting
          ? `${deleting.username} will no longer be able to sign in. Their name stays on the records and audit entries they created.`
          : ''}
        confirmLabel="Delete user" destructive busy={busy}
        onCancel={() => setDeleting(null)}
        onConfirm={remove}
      />
    </Box>
  )
}
'''

FILES["src/pages/AuditPage.tsx"] = '''import { Box, Chip, Stack, TextField, Typography } from '@mui/material'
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
'''

FILES["src/pages/BackupPage.tsx"] = '''import {
  Alert, Box, Button, Chip, Grid, IconButton, Stack, TextField, Tooltip, Typography,
} from '@mui/material'
import BackupIcon from '@mui/icons-material/BackupOutlined'
import RestoreIcon from '@mui/icons-material/RestoreOutlined'
import DownloadIcon from '@mui/icons-material/FileDownloadOutlined'
import DeleteIcon from '@mui/icons-material/DeleteOutline'
import { useState } from 'react'
import { api, errorMessage, openDocument } from '../api/client'
import type { BackupFile, SettingsSummary } from '../api/types'
import { useApiData, useApiList } from '../hooks/useApiData'
import { PageHeader } from '../components/PageHeader'
import { DataTable, type Column } from '../components/DataTable'
import { SectionCard } from '../components/SectionCard'
import { StatCard } from '../components/StatCard'
import { FormDialog } from '../components/FormDialog'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { ErrorState } from '../components/EmptyState'
import { useToast } from '../components/ToastProvider'
import { fileSize, formatDateTime } from '../util/format'

interface RestorePreview {
  fileName: string
  createdAt: string
  applicationVersion: string
  tableCount: number
  sizeBytes: number
  valid: boolean
  problem?: string
}

export function BackupPage() {
  const [createOpen, setCreateOpen] = useState(false)
  const [label, setLabel] = useState('')
  const [busy, setBusy] = useState(false)

  const [restoring, setRestoring] = useState<BackupFile | null>(null)
  const [preview, setPreview] = useState<RestorePreview | null>(null)
  const [deleting, setDeleting] = useState<BackupFile | null>(null)

  const { items, loading, error, reload } = useApiList<BackupFile>('/backup')
  const { data: summary } = useApiData<SettingsSummary>('/settings/summary')
  const toast = useToast()

  const create = async () => {
    setBusy(true)
    try {
      const { data } = await api.post('/backup', { label: label || null })
      toast.success(`${data.fileName} written (${fileSize(data.sizeBytes)}).`)
      setCreateOpen(false)
      setLabel('')
      reload()
    } catch (e) {
      toast.error(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const openRestore = async (file: BackupFile) => {
    setRestoring(file)
    setPreview(null)
    try {
      const { data } = await api.get<RestorePreview>(`/backup/${file.fileName}/inspect`)
      setPreview(data)
    } catch (e) {
      toast.error(errorMessage(e))
      setRestoring(null)
    }
  }

  const restore = async () => {
    if (!restoring) return
    setBusy(true)
    try {
      const { data } = await api.post('/backup/restore',
        { fileName: restoring.fileName, confirm: true })
      toast.success(data.message)
      setRestoring(null)
      // The user table came from the backup, so the session must be re-established.
      setTimeout(() => window.location.reload(), 2500)
    } catch (e) {
      toast.error(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const remove = async () => {
    if (!deleting) return
    setBusy(true)
    try {
      await api.delete(`/backup/${deleting.fileName}`)
      toast.success('Backup deleted.')
      setDeleting(null)
      reload()
    } catch (e) {
      toast.error(errorMessage(e))
      setDeleting(null)
    } finally {
      setBusy(false)
    }
  }

  const columns: Column<BackupFile>[] = [
    { key: 'file', label: 'Backup file', value: (b) => b.fileName,
      render: (b) => (
        <Stack direction="row" spacing={1} alignItems="center">
          <Typography variant="body2" sx={{ fontFamily: 'Consolas, monospace' }}>
            {b.fileName}
          </Typography>
          {b.automatic && (
            <Chip label="automatic" size="small" variant="outlined"
                  sx={{ height: 18, fontSize: '0.58rem' }} />
          )}
        </Stack>
      ) },
    { key: 'created', label: 'Taken', value: (b) => b.createdAt,
      render: (b) => formatDateTime(b.createdAt) },
    { key: 'size', label: 'Size', align: 'right', value: (b) => b.sizeBytes,
      render: (b) => fileSize(b.sizeBytes) },
    { key: 'actions', label: '', align: 'right', sortable: false, width: 130,
      render: (b) => (
        <Stack direction="row" spacing={0.5} justifyContent="flex-end">
          <Tooltip title="Restore from this backup">
            <IconButton size="small" color="warning" onClick={() => openRestore(b)}>
              <RestoreIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="Save a copy elsewhere">
            <IconButton
              size="small"
              onClick={() => openDocument(`/backup/${b.fileName}/download`, b.fileName)
                .catch((e) => toast.error(errorMessage(e)))}
            >
              <DownloadIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="Delete">
            <IconButton size="small" color="error" onClick={() => setDeleting(b)}>
              <DeleteIcon fontSize="small" />
            </IconButton>
          </Tooltip>
        </Stack>
      ) },
  ]

  if (error) return <ErrorState message={error} onRetry={reload} />

  const totalSize = items.reduce((s, b) => s + b.sizeBytes, 0)
  const newest = items[0]

  return (
    <Box>
      <PageHeader
        title="Backup and restore"
        subtitle="Your business records live on this PC. Keep copies elsewhere."
        actions={
          <Button variant="contained" startIcon={<BackupIcon />}
                  onClick={() => setCreateOpen(true)}>
            Back up now
          </Button>
        }
      />

      <Grid container spacing={2} sx={{ mb: 3 }}>
        <Grid size={{ xs: 12, sm: 4 }}>
          <StatCard label="Backups on this PC" value={items.length}
                    hint={fileSize(totalSize)} />
        </Grid>
        <Grid size={{ xs: 12, sm: 4 }}>
          <StatCard
            label="Most recent"
            value={newest ? formatDateTime(newest.createdAt) : 'None yet'}
            tone={newest ? 'success' : 'error'}
          />
        </Grid>
        <Grid size={{ xs: 12, sm: 4 }}>
          <StatCard label="Automatic backups" value="Daily at 9:30 PM"
                    hint="Configurable under Settings" />
        </Grid>
      </Grid>

      <Alert severity="warning" sx={{ mb: 2 }}>
        A backup holds the database only. Photographs and generated PDFs live beside
        it in the data folder. For a complete off-site archive, copy the whole folder:
        <Box component="code" sx={{ display: 'block', mt: 0.5, fontSize: '0.8rem' }}>
          {summary?.dataDirectory ?? 'the application data folder'}
        </Box>
      </Alert>

      <DataTable
        columns={columns} rows={items} loading={loading}
        getRowKey={(b) => b.fileName}
        initialSort={{ key: 'created', direction: 'desc' }}
        emptyTitle="No backups yet"
        emptyDescription="Take one now. Automatic backups also run every evening."
        emptyAction={
          <Button variant="contained" onClick={() => setCreateOpen(true)}>Back up now</Button>
        }
      />

      <Box sx={{ mt: 3 }}>
        <SectionCard title="How restoring works">
          <Stack spacing={1.25}>
            <Typography variant="body2" color="text.secondary">
              1. A safety snapshot of your current data is taken first, so a mistaken
              restore can itself be undone.
            </Typography>
            <Typography variant="body2" color="text.secondary">
              2. The backup is validated before anything is changed. A file that is not
              a TorqueBay backup is refused.
            </Typography>
            <Typography variant="body2" color="text.secondary">
              3. Every record is then replaced with the contents of the backup. This is
              a replacement, not a merge, so anything created after the backup was taken
              is gone.
            </Typography>
            <Typography variant="body2" color="text.secondary">
              4. You are signed out and must sign in again, because the user accounts
              also come from the backup.
            </Typography>
          </Stack>
        </SectionCard>
      </Box>

      <FormDialog
        open={createOpen}
        title="Take a backup"
        onClose={() => setCreateOpen(false)}
        onSubmit={create}
        busy={busy}
        maxWidth="xs"
        submitLabel="Back up now"
      >
        <Alert severity="info">
          Writes a dated ZIP into the backups folder. Manual backups are never
          deleted automatically.
        </Alert>
        <TextField
          label="Label (optional)" value={label} fullWidth autoFocus
          onChange={(e) => setLabel(e.target.value)}
          helperText="Shows up in the file name, e.g. before-price-change."
        />
      </FormDialog>

      <ConfirmDialog
        open={Boolean(restoring)}
        title="Restore from this backup?"
        message={preview
          ? preview.valid
            ? `${restoring?.fileName}\\n\\nTaken: ${preview.createdAt}\\nApplication version: ${preview.applicationVersion}\\nTables: ${preview.tableCount}\\n\\nEVERY current record will be replaced by the contents of this backup. Anything entered since it was taken will be lost. A safety snapshot of your current data is saved first.`
            : `This file cannot be restored.\\n\\n${preview.problem}`
          : 'Checking the backup...'}
        confirmLabel="Replace all data"
        destructive
        busy={busy}
        requireTyping={preview?.valid ? 'RESTORE' : undefined}
        onCancel={() => { setRestoring(null); setPreview(null) }}
        onConfirm={preview?.valid ? restore : () => { setRestoring(null); setPreview(null) }}
      />

      <ConfirmDialog
        open={Boolean(deleting)}
        title="Delete this backup?"
        message={deleting
          ? `${deleting.fileName} will be removed from this PC. Make sure you have another copy if you still need it.`
          : ''}
        confirmLabel="Delete" destructive busy={busy}
        onCancel={() => setDeleting(null)}
        onConfirm={remove}
      />
    </Box>
  )
}
'''


def main():
    for name, body in FILES.items():
        target = ROOT / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
    print("wrote %d files" % len(FILES))


if __name__ == "__main__":
    main()
