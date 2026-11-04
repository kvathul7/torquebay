import {
  Box, CircularProgress, Paper, Stack, Table, TableBody, TableCell, TableContainer,
  TableHead, TablePagination, TableRow, TableSortLabel, Typography,
} from '@mui/material'
import { useMemo, useState, type ReactNode } from 'react'
import { EmptyState } from './EmptyState'

export interface Column<T> {
  key: string
  label: string
  /** Cell renderer. Return a string/number for sortable text columns. */
  render: (row: T) => ReactNode
  /** Value used for sorting and searching; defaults to the rendered string. */
  value?: (row: T) => string | number
  align?: 'left' | 'right' | 'center'
  width?: number | string
  sortable?: boolean
  hideBelow?: 'sm' | 'md' | 'lg'
}

/**
 * The one table used by every list screen: client-side sort, paging and an
 * empty state. All data is local, so sorting in the browser is both instant
 * and simpler than paging the API.
 */
export function DataTable<T>({
  columns, rows, loading, emptyTitle, emptyDescription, emptyAction,
  getRowKey, onRowClick, dense = true, initialSort, rowsPerPageOptions = [25, 50, 100],
  footer,
}: {
  columns: Column<T>[]
  rows: T[]
  loading?: boolean
  emptyTitle?: string
  emptyDescription?: string
  emptyAction?: ReactNode
  getRowKey: (row: T, index: number) => string | number
  onRowClick?: (row: T) => void
  dense?: boolean
  initialSort?: { key: string; direction: 'asc' | 'desc' }
  rowsPerPageOptions?: number[]
  footer?: ReactNode
}) {
  const [sortKey, setSortKey] = useState(initialSort?.key ?? '')
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>(initialSort?.direction ?? 'asc')
  const [page, setPage] = useState(0)
  const [perPage, setPerPage] = useState(rowsPerPageOptions[0])

  const sorted = useMemo(() => {
    if (!sortKey) return rows
    const column = columns.find((c) => c.key === sortKey)
    if (!column) return rows
    const valueOf = (row: T) => {
      if (column.value) return column.value(row)
      const rendered = column.render(row)
      return typeof rendered === 'string' || typeof rendered === 'number' ? rendered : ''
    }
    return [...rows].sort((a, b) => {
      const av = valueOf(a)
      const bv = valueOf(b)
      let cmp: number
      if (typeof av === 'number' && typeof bv === 'number') cmp = av - bv
      else cmp = String(av).localeCompare(String(bv), undefined, { numeric: true })
      return sortDir === 'asc' ? cmp : -cmp
    })
  }, [rows, columns, sortKey, sortDir])

  const paged = useMemo(
    () => sorted.slice(page * perPage, page * perPage + perPage),
    [sorted, page, perPage],
  )

  const toggleSort = (key: string) => {
    if (sortKey === key) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'))
    } else {
      setSortKey(key)
      setSortDir('asc')
    }
  }

  const hideSx = (hideBelow?: 'sm' | 'md' | 'lg') =>
    hideBelow ? { display: { xs: 'none', [hideBelow]: 'table-cell' } } : undefined

  if (loading) {
    return (
      <Paper sx={{ py: 8, display: 'flex', justifyContent: 'center' }}>
        <Stack alignItems="center" spacing={2}>
          <CircularProgress size={28} />
          <Typography variant="body2" color="text.secondary">Loading</Typography>
        </Stack>
      </Paper>
    )
  }

  if (rows.length === 0) {
    return (
      <Paper>
        <EmptyState
          title={emptyTitle ?? 'Nothing here yet'}
          description={emptyDescription}
          action={emptyAction}
        />
      </Paper>
    )
  }

  return (
    <Paper>
      <TableContainer>
        <Table size={dense ? 'small' : 'medium'} stickyHeader>
          <TableHead>
            <TableRow>
              {columns.map((c) => (
                <TableCell
                  key={c.key}
                  align={c.align}
                  sx={{ width: c.width, ...hideSx(c.hideBelow) }}
                >
                  {c.sortable === false ? c.label : (
                    <TableSortLabel
                      active={sortKey === c.key}
                      direction={sortKey === c.key ? sortDir : 'asc'}
                      onClick={() => toggleSort(c.key)}
                    >
                      {c.label}
                    </TableSortLabel>
                  )}
                </TableCell>
              ))}
            </TableRow>
          </TableHead>
          <TableBody>
            {paged.map((row, index) => (
              <TableRow
                key={getRowKey(row, index)}
                hover
                onClick={onRowClick ? () => onRowClick(row) : undefined}
                sx={{ cursor: onRowClick ? 'pointer' : 'default' }}
              >
                {columns.map((c) => (
                  <TableCell key={c.key} align={c.align} sx={hideSx(c.hideBelow)}>
                    {c.render(row)}
                  </TableCell>
                ))}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>
      {footer}
      {sorted.length > rowsPerPageOptions[0] && (
        <TablePagination
          component="div"
          count={sorted.length}
          page={page}
          onPageChange={(_, p) => setPage(p)}
          rowsPerPage={perPage}
          onRowsPerPageChange={(e) => { setPerPage(Number(e.target.value)); setPage(0) }}
          rowsPerPageOptions={rowsPerPageOptions}
        />
      )}
      <Box sx={{ display: 'none' }} aria-hidden />
    </Paper>
  )
}
