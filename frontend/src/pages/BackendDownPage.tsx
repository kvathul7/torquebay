import { Box, Button, Card, CardContent, Stack, Typography } from '@mui/material'
import ReportProblemOutlinedIcon from '@mui/icons-material/ReportProblemOutlined'

/**
 * Shown when the API cannot be reached at all, which for a desktop build means
 * the bundled service has stopped. Tells the owner what to do rather than
 * showing a blank screen.
 */
export function BackendDownPage({ onRetry }: { onRetry: () => void }) {
  return (
    <Box sx={{
      minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', p: 3,
    }}>
      <Card sx={{ maxWidth: 520 }}>
        <CardContent sx={{ p: 4 }}>
          <Stack spacing={2.5} alignItems="center" textAlign="center">
            <ReportProblemOutlinedIcon sx={{ fontSize: 48, color: 'warning.main' }} />
            <Typography variant="h6">The TorqueBay service is not running</Typography>
            <Typography variant="body2" color="text.secondary">
              The application could not reach its own service on this PC. Your
              business data is untouched and still on this machine.
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Close TorqueBay completely and open it again from the desktop
              icon. If it keeps happening, restart Windows and try once more.
            </Typography>
            <Button variant="contained" onClick={onRetry}>Try connecting again</Button>
          </Stack>
        </CardContent>
      </Card>
    </Box>
  )
}
