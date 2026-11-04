import { Card, CardContent, Divider, Stack, Typography } from '@mui/material'
import type { ReactNode } from 'react'

export function SectionCard({ title, subtitle, actions, children, dense }: {
  title: string
  subtitle?: string
  actions?: ReactNode
  children: ReactNode
  dense?: boolean
}) {
  return (
    <Card sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <Stack direction="row" alignItems="center" justifyContent="space-between"
             sx={{ px: 2.25, py: 1.75, gap: 1 }}>
        <Stack sx={{ minWidth: 0 }}>
          <Typography variant="subtitle2" noWrap>{title}</Typography>
          {subtitle && (
            <Typography variant="caption" color="text.secondary" noWrap>{subtitle}</Typography>
          )}
        </Stack>
        {actions && <Stack direction="row" spacing={0.5} flexShrink={0}>{actions}</Stack>}
      </Stack>
      <Divider />
      <CardContent sx={{
        flex: 1, p: dense ? 0 : 2.25,
        '&:last-child': { pb: dense ? 0 : 2.25 },
      }}>
        {children}
      </CardContent>
    </Card>
  )
}
