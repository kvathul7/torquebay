import { Box, Typography } from '@mui/material'

/** The application mark. Inline SVG so it works with no network at all. */
export function Logo({ size = 36, showText = true, subtitle }:
  { size?: number; showText?: boolean; subtitle?: string }) {
  return (
    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }} className="no-select">
      <Box
        component="svg"
        viewBox="0 0 128 128"
        sx={{ width: size, height: size, flexShrink: 0 }}
        aria-label="TorqueBay"
      >
        <defs>
          <linearGradient id="tbMark" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="#FF8A3D" />
            <stop offset="1" stopColor="#FF5A00" />
          </linearGradient>
        </defs>
        <rect width="128" height="128" rx="28" fill="#1B1F26" />
        <rect x="14" y="58" width="100" height="7" rx="3.5" fill="url(#tbMark)" />
        <rect x="14" y="72" width="64" height="5" rx="2.5" fill="url(#tbMark)" opacity="0.55" />
        <rect x="14" y="83" width="38" height="4" rx="2" fill="url(#tbMark)" opacity="0.3" />
        <path
          d="M22 50 L34 32 Q37 28 42 28 L78 28 Q84 28 88 33 L100 50 Z"
          fill="none" stroke="#F2F4F7" strokeWidth="5" strokeLinejoin="round"
        />
        <circle cx="42" cy="50" r="6" fill="#F2F4F7" />
        <circle cx="86" cy="50" r="6" fill="#F2F4F7" />
      </Box>
      {showText && (
        <Box sx={{ minWidth: 0 }}>
          <Typography variant="subtitle1" sx={{ fontWeight: 800, lineHeight: 1.1 }} noWrap>
            TorqueBay
          </Typography>
          {/* The subtitle is the buyer's own workshop name once they have
              completed setup; until then it falls back to the product line. */}
          <Typography variant="caption" color="text.secondary" noWrap>
            {subtitle || 'Workshop Management'}
          </Typography>
        </Box>
      )}
    </Box>
  )
}
