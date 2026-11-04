import {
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
