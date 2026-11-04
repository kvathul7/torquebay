import {
  Dialog, DialogContent, InputAdornment, List, ListItemButton, ListItemText,
  Stack, TextField, Typography, Chip, Divider,
} from '@mui/material'
import SearchIcon from '@mui/icons-material/Search'
import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import type { Customer, JobCardSummary, Vehicle } from '../api/types'
import { EmptyState } from './EmptyState'

interface Hit {
  kind: 'Customer' | 'Vehicle' | 'Job card'
  primary: string
  secondary: string
  path: string
}

/** Ctrl+K search across customers, vehicles and job cards. */
export function GlobalSearch({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [query, setQuery] = useState('')
  const [hits, setHits] = useState<Hit[]>([])
  const [searching, setSearching] = useState(false)
  const navigate = useNavigate()
  const inputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    if (open) {
      setQuery('')
      setHits([])
      setTimeout(() => inputRef.current?.focus(), 80)
    }
  }, [open])

  useEffect(() => {
    const term = query.trim()
    if (term.length < 2) {
      setHits([])
      return
    }
    let cancelled = false
    setSearching(true)
    // Debounced so typing does not fire a request per keystroke.
    const timer = window.setTimeout(async () => {
      const found: Hit[] = []
      try {
        const [customers, vehicles, jobs] = await Promise.all([
          api.get<Customer[]>('/customers', { params: { q: term } }).catch(() => ({ data: [] })),
          api.get<Vehicle[]>('/vehicles', { params: { q: term } }).catch(() => ({ data: [] })),
          api.get<JobCardSummary[]>('/job-cards', { params: { q: term } }).catch(() => ({ data: [] })),
        ])
        customers.data.slice(0, 6).forEach((c) => found.push({
          kind: 'Customer', primary: c.name,
          secondary: [c.phone, c.city].filter(Boolean).join(' - '),
          path: `/customers/${c.id}`,
        }))
        vehicles.data.slice(0, 6).forEach((v) => found.push({
          kind: 'Vehicle', primary: v.registrationNo,
          secondary: [v.brand, v.model, v.color].filter(Boolean).join(' '),
          path: `/vehicles/${v.id}`,
        }))
        jobs.data.slice(0, 6).forEach((j) => found.push({
          kind: 'Job card', primary: j.jobCard.jobNumber,
          secondary: `${j.registrationNo} - ${j.customerName}`,
          path: `/job-cards/${j.jobCard.id}`,
        }))
      } catch {
        // Search failing is not worth an error dialog.
      }
      if (!cancelled) {
        setHits(found)
        setSearching(false)
      }
    }, 280)
    return () => { cancelled = true; window.clearTimeout(timer) }
  }, [query])

  const open_ = (path: string) => {
    navigate(path)
    onClose()
  }

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth
            slotProps={{ paper: { sx: { position: 'fixed', top: 80, m: 0 } } }}>
      <DialogContent sx={{ p: 0 }}>
        <TextField
          inputRef={inputRef}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search a customer, registration number or job card"
          fullWidth
          size="medium"
          slotProps={{
            input: {
              disableUnderline: true,
              startAdornment: (
                <InputAdornment position="start">
                  <SearchIcon sx={{ color: 'text.disabled' }} />
                </InputAdornment>
              ),
            },
          }}
          sx={{
            px: 2, py: 1.5,
            '& fieldset': { border: 'none' },
          }}
        />
        <Divider />
        {hits.length === 0 ? (
          <EmptyState
            title={query.trim().length < 2 ? 'Start typing'
              : searching ? 'Searching' : 'No matches'}
            description={query.trim().length < 2
              ? 'Two characters are enough. Try a phone number or a registration.'
              : searching ? undefined : 'Nothing matched that. Check the spelling.'}
          />
        ) : (
          <List disablePadding sx={{ maxHeight: 420, overflowY: 'auto' }}>
            {hits.map((h) => (
              <ListItemButton key={`${h.kind}-${h.path}`} onClick={() => open_(h.path)}>
                <ListItemText
                  primary={
                    <Stack direction="row" spacing={1} alignItems="center">
                      <Typography variant="body2" fontWeight={600}>{h.primary}</Typography>
                      <Chip label={h.kind} size="small"
                            sx={{ height: 18, fontSize: '0.6rem' }} />
                    </Stack>
                  }
                  secondary={h.secondary}
                  slotProps={{ secondary: { variant: 'caption' } }}
                />
              </ListItemButton>
            ))}
          </List>
        )}
      </DialogContent>
    </Dialog>
  )
}
