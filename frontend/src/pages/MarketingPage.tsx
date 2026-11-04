import {
  Alert, Autocomplete, Box, Button, Card, CardMedia, Chip, Divider, IconButton, MenuItem, Stack, Tab, Tabs, TextField, Tooltip, Typography,
} from '@mui/material'
import Grid from '@mui/material/Grid2'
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
