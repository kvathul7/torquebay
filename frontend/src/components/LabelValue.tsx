import { Stack, Typography } from '@mui/material'
import type { ReactNode } from 'react'

export function LabelValue({ label, value, mono }:
  { label: string; value: ReactNode; mono?: boolean }) {
  return (
    <Stack spacing={0.25} sx={{ minWidth: 0 }}>
      <Typography variant="overline" color="text.secondary" noWrap>{label}</Typography>
      <Typography
        variant="body2"
        sx={{ fontWeight: 600, fontFamily: mono ? 'Consolas, monospace' : undefined }}
      >
        {value ?? '-'}
      </Typography>
    </Stack>
  )
}
