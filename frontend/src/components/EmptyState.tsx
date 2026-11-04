import { Box, Button, Stack, Typography } from '@mui/material'
import InboxOutlinedIcon from '@mui/icons-material/InboxOutlined'
import type { ReactNode } from 'react'

export function EmptyState({ title, description, action, icon }: {
  title: string
  description?: string
  action?: ReactNode
  icon?: ReactNode
}) {
  return (
    <Stack alignItems="center" spacing={1.5} sx={{ py: 7, px: 3, textAlign: 'center' }}>
      <Box sx={{
        width: 58, height: 58, borderRadius: '50%', display: 'flex',
        alignItems: 'center', justifyContent: 'center',
        bgcolor: 'rgba(255,255,255,0.04)', color: 'text.disabled',
      }}>
        {icon ?? <InboxOutlinedIcon fontSize="large" />}
      </Box>
      <Typography variant="subtitle1" fontWeight={700}>{title}</Typography>
      {description && (
        <Typography variant="body2" color="text.secondary" sx={{ maxWidth: 440 }}>
          {description}
        </Typography>
      )}
      {action}
    </Stack>
  )
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <EmptyState
      title="That did not load"
      description={message}
      action={onRetry ? <Button onClick={onRetry} variant="outlined">Try again</Button> : undefined}
    />
  )
}
