import { Box, Card, CardContent, Stack, Typography } from '@mui/material'
import type { ReactNode } from 'react'

export function StatCard({ label, value, hint, icon, tone = 'default', onClick }: {
  label: string
  value: ReactNode
  hint?: string
  icon?: ReactNode
  tone?: 'default' | 'accent' | 'success' | 'warning' | 'error'
  onClick?: () => void
}) {
  const toneColor = {
    default: 'text.primary',
    accent: 'primary.main',
    success: 'success.main',
    warning: 'warning.main',
    error: 'error.main',
  }[tone]

  return (
    <Card
      onClick={onClick}
      sx={{
        height: '100%',
        cursor: onClick ? 'pointer' : 'default',
        '&:hover': onClick
          ? { borderColor: 'primary.main', transform: 'translateY(-2px)' }
          : undefined,
      }}
    >
      <CardContent sx={{ py: 2, px: 2.25, '&:last-child': { pb: 2 } }}>
        <Stack direction="row" spacing={1.5} alignItems="flex-start">
          {icon && (
            <Box sx={{
              width: 38, height: 38, borderRadius: 2, display: 'flex',
              alignItems: 'center', justifyContent: 'center', flexShrink: 0,
              bgcolor: 'rgba(255,107,26,0.12)', color: 'primary.main',
            }}>
              {icon}
            </Box>
          )}
          <Box sx={{ minWidth: 0, flex: 1 }}>
            <Typography variant="overline" color="text.secondary" display="block" noWrap>
              {label}
            </Typography>
            <Typography variant="h6" sx={{ color: toneColor, lineHeight: 1.25 }} noWrap>
              {value}
            </Typography>
            {hint && (
              <Typography variant="caption" color="text.secondary" noWrap display="block">
                {hint}
              </Typography>
            )}
          </Box>
        </Stack>
      </CardContent>
    </Card>
  )
}
