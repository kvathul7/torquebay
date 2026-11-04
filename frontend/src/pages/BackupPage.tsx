import {
  Alert, Box, Button, Chip, IconButton, Stack, TextField, Tooltip, Typography,
} from '@mui/material'
import Grid from '@mui/material/Grid2'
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
            ? `${restoring?.fileName}\n\nTaken: ${preview.createdAt}\nApplication version: ${preview.applicationVersion}\nTables: ${preview.tableCount}\n\nEVERY current record will be replaced by the contents of this backup. Anything entered since it was taken will be lost. A safety snapshot of your current data is saved first.`
            : `This file cannot be restored.\n\n${preview.problem}`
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
