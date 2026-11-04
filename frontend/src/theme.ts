import { createTheme } from '@mui/material/styles'

/**
 * Premium automotive workshop palette: dark charcoal ground, light grey type,
 * a single orange accent used only for things that matter (money, primary
 * actions, active navigation).
 */
export const ACCENT = '#FF6B1A'

export const torqueBayTheme = createTheme({
  palette: {
    mode: 'dark',
    primary: { main: ACCENT, light: '#FF9152', dark: '#D44F00', contrastText: '#120D08' },
    secondary: { main: '#4FA8FF' },
    success: { main: '#34C27B' },
    warning: { main: '#F5A524' },
    error: { main: '#F0484B' },
    info: { main: '#4FA8FF' },
    background: { default: '#0E1013', paper: '#15181D' },
    text: { primary: '#F2F4F7', secondary: '#9AA3AF', disabled: '#5C646F' },
    divider: 'rgba(255,255,255,0.08)',
  },
  shape: { borderRadius: 12 },
  typography: {
    fontFamily: ['Segoe UI', 'system-ui', 'Roboto', 'Helvetica', 'Arial', 'sans-serif'].join(','),
    h4: { fontWeight: 700, letterSpacing: '-0.5px' },
    h5: { fontWeight: 700, letterSpacing: '-0.3px' },
    h6: { fontWeight: 700, letterSpacing: '-0.2px' },
    subtitle2: { fontWeight: 600 },
    button: { textTransform: 'none', fontWeight: 600 },
    overline: { letterSpacing: '1.4px', fontWeight: 700, fontSize: '0.68rem' },
  },
  components: {
    MuiCssBaseline: {
      styleOverrides: {
        '*::-webkit-scrollbar': { width: 10, height: 10 },
        '*::-webkit-scrollbar-track': { background: '#0E1013' },
        '*::-webkit-scrollbar-thumb': {
          background: '#2A2F37', borderRadius: 8, border: '2px solid #0E1013',
        },
        '*::-webkit-scrollbar-thumb:hover': { background: '#3A414B' },
        // Electron: never show a text cursor on chrome, and no drag-select of the UI
        '.no-select': { userSelect: 'none' },
      },
    },
    MuiPaper: {
      styleOverrides: {
        root: { backgroundImage: 'none', border: '1px solid rgba(255,255,255,0.06)' },
      },
    },
    MuiCard: {
      defaultProps: { elevation: 0 },
      styleOverrides: {
        root: {
          backgroundColor: '#15181D',
          border: '1px solid rgba(255,255,255,0.07)',
          transition: 'border-color 160ms ease, transform 160ms ease',
        },
      },
    },
    MuiButton: {
      defaultProps: { disableElevation: true },
      styleOverrides: { root: { borderRadius: 10, paddingInline: 16 } },
    },
    MuiTableCell: {
      styleOverrides: {
        head: {
          backgroundColor: '#1A1E24',
          color: '#9AA3AF',
          fontWeight: 700,
          fontSize: '0.74rem',
          letterSpacing: '0.7px',
          textTransform: 'uppercase',
          borderBottom: '1px solid rgba(255,255,255,0.08)',
          whiteSpace: 'nowrap',
        },
        body: { borderBottom: '1px solid rgba(255,255,255,0.05)' },
      },
    },
    MuiTableRow: {
      styleOverrides: {
        root: { '&:hover': { backgroundColor: 'rgba(255,255,255,0.028)' } },
      },
    },
    MuiChip: { styleOverrides: { root: { fontWeight: 600, borderRadius: 7 } } },
    MuiTextField: { defaultProps: { size: 'small' } },
    MuiSelect: { defaultProps: { size: 'small' } },
    MuiTooltip: { defaultProps: { arrow: true } },
    MuiDialog: { styleOverrides: { paper: { backgroundImage: 'none' } } },
    MuiLinearProgress: { styleOverrides: { root: { borderRadius: 4, height: 6 } } },
  },
})
