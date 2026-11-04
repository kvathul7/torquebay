import { Box, Breadcrumbs, Link, Stack, Typography } from '@mui/material'
import { Link as RouterLink } from 'react-router-dom'
import type { ReactNode } from 'react'

export function PageHeader({ title, subtitle, actions, crumbs }: {
  title: string
  subtitle?: string
  actions?: ReactNode
  crumbs?: { label: string; to?: string }[]
}) {
  return (
    <Box sx={{ mb: 3 }}>
      {crumbs && crumbs.length > 0 && (
        <Breadcrumbs sx={{ mb: 0.75, fontSize: '0.8rem' }}>
          {crumbs.map((c) => c.to ? (
            <Link key={c.label} component={RouterLink} to={c.to}
                  underline="hover" color="text.secondary">
              {c.label}
            </Link>
          ) : (
            <Typography key={c.label} variant="body2" color="text.primary">{c.label}</Typography>
          ))}
        </Breadcrumbs>
      )}
      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}
             justifyContent="space-between" alignItems={{ sm: 'center' }}>
        <Box sx={{ minWidth: 0 }}>
          <Typography variant="h5" noWrap>{title}</Typography>
          {subtitle && (
            <Typography variant="body2" color="text.secondary" sx={{ mt: 0.25 }}>
              {subtitle}
            </Typography>
          )}
        </Box>
        {actions && (
          <Stack direction="row" spacing={1} flexShrink={0} alignItems="center">
            {actions}
          </Stack>
        )}
      </Stack>
    </Box>
  )
}
