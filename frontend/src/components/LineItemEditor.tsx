import {
  Autocomplete, Box, Button, Divider, IconButton, MenuItem, Stack, TextField, Typography,
} from '@mui/material'
import DeleteIcon from '@mui/icons-material/DeleteOutline'
import type { LineItemType, Product, ServiceCatalogItem } from '../api/types'
import { money, quantity } from '../util/format'

export interface LineDraft {
  itemType: LineItemType
  productId: number | null
  serviceId: number | null
  description: string
  quantity: string
  unitPrice: string
}

export const BLANK_LINE: LineDraft = {
  itemType: 'OTHER', productId: null, serviceId: null,
  description: '', quantity: '1', unitPrice: '',
}

export function lineTotal(line: LineDraft): number {
  return Number(line.quantity || 1) * Number(line.unitPrice || 0)
}

export function linesSubtotal(lines: LineDraft[]): number {
  return lines.reduce((sum, l) => sum + lineTotal(l), 0)
}

/**
 * The quotation and invoice line editor. Picking from the service catalogue or
 * the parts list fills in the description and price, which is how a counter
 * builds a bill quickly without mistyping rates.
 */
export function LineItemEditor({ lines, onChange, services, products, disabled }: {
  lines: LineDraft[]
  onChange: (lines: LineDraft[]) => void
  services: ServiceCatalogItem[]
  products: Product[]
  disabled?: boolean
}) {
  const update = (index: number, patch: Partial<LineDraft>) =>
    onChange(lines.map((l, i) => (i === index ? { ...l, ...patch } : l)))

  const remove = (index: number) => onChange(lines.filter((_, i) => i !== index))

  const addService = (s: ServiceCatalogItem) => onChange([...lines, {
    itemType: 'SERVICE', productId: null, serviceId: s.id,
    description: s.name, quantity: '1', unitPrice: String(s.defaultPrice),
  }])

  const addProduct = (p: Product) => onChange([...lines, {
    itemType: 'PART', productId: p.id, serviceId: null,
    description: p.name, quantity: '1', unitPrice: String(p.sellingPrice),
  }])

  return (
    <Stack spacing={2}>
      <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
        <Autocomplete
          sx={{ flex: 1 }}
          disabled={disabled}
          options={services.filter((s) => s.active)}
          groupBy={(s) => s.category ?? 'Other'}
          getOptionLabel={(s) => `${s.name}  -  ${money(s.defaultPrice)}`}
          value={null}
          blurOnSelect
          onChange={(_, value) => value && addService(value)}
          renderInput={(params) => <TextField {...params} label="Add a service" />}
        />
        <Autocomplete
          sx={{ flex: 1 }}
          disabled={disabled}
          options={products.filter((p) => p.active)}
          getOptionLabel={(p) =>
            `${p.name} (${p.sku})  -  ${money(p.sellingPrice)}  -  ${quantity(p.stockQuantity)} ${p.unit} in stock`}
          value={null}
          blurOnSelect
          onChange={(_, value) => value && addProduct(value)}
          renderInput={(params) => <TextField {...params} label="Add a part from stock" />}
        />
      </Stack>

      <Divider />

      {lines.length === 0 ? (
        <Typography variant="body2" color="text.disabled" sx={{ py: 1 }}>
          No lines yet. Pick a service or a part above, or add a free-text line.
        </Typography>
      ) : (
        <Stack spacing={1}>
          {lines.map((line, index) => (
            <Stack key={index} direction={{ xs: 'column', md: 'row' }} spacing={1}
                   alignItems={{ md: 'flex-start' }}>
              <TextField
                select label="Type" value={line.itemType} sx={{ width: { xs: '100%', md: 116 } }}
                disabled={disabled}
                onChange={(e) => update(index, { itemType: e.target.value as LineItemType })}
              >
                <MenuItem value="SERVICE">Service</MenuItem>
                <MenuItem value="PART">Part</MenuItem>
                <MenuItem value="LABOUR">Labour</MenuItem>
                <MenuItem value="OTHER">Other</MenuItem>
              </TextField>
              <TextField
                label="Description" value={line.description} sx={{ flex: 1 }} disabled={disabled}
                onChange={(e) => update(index, { description: e.target.value })}
              />
              <TextField
                label="Qty" value={line.quantity} type="number"
                sx={{ width: { xs: '100%', md: 86 } }} disabled={disabled}
                onChange={(e) => update(index, { quantity: e.target.value })}
              />
              <TextField
                label="Rate" value={line.unitPrice} type="number"
                sx={{ width: { xs: '100%', md: 120 } }} disabled={disabled}
                onChange={(e) => update(index, { unitPrice: e.target.value })}
              />
              <Box sx={{ width: { xs: '100%', md: 116 }, pt: { md: 1 } }}>
                <Typography variant="body2" align="right" fontWeight={600}>
                  {money(lineTotal(line))}
                </Typography>
              </Box>
              {!disabled && (
                <IconButton onClick={() => remove(index)} sx={{ mt: { md: 0.25 } }}>
                  <DeleteIcon fontSize="small" />
                </IconButton>
              )}
            </Stack>
          ))}
        </Stack>
      )}

      {!disabled && (
        <Button size="small" sx={{ alignSelf: 'flex-start' }}
                onClick={() => onChange([...lines, { ...BLANK_LINE }])}>
          Add a free-text line
        </Button>
      )}
    </Stack>
  )
}

/** The subtotal / discount / tax / total block shared by both documents. */
export function TotalsPanel({
  subtotal, discount, taxPercent, taxLabel, onDiscountChange, onTaxChange,
  paid, balance, disabled,
}: {
  subtotal: number
  discount: string
  taxPercent: string
  taxLabel: string
  onDiscountChange?: (value: string) => void
  onTaxChange?: (value: string) => void
  paid?: number
  balance?: number
  disabled?: boolean
}) {
  const discountValue = Number(discount || 0)
  const taxable = Math.max(subtotal - discountValue, 0)
  const taxValue = taxable * Number(taxPercent || 0) / 100
  const total = taxable + taxValue

  const row = (label: string, value: string, strong?: boolean) => (
    <Stack direction="row" justifyContent="space-between" sx={{ py: 0.4 }}>
      <Typography variant="body2" color={strong ? 'text.primary' : 'text.secondary'}
                  fontWeight={strong ? 700 : 400}>
        {label}
      </Typography>
      <Typography variant="body2" fontWeight={strong ? 700 : 500}>{value}</Typography>
    </Stack>
  )

  return (
    <Stack spacing={1.5}>
      {onDiscountChange && (
        <Stack direction="row" spacing={2}>
          <TextField
            label="Discount" value={discount} type="number" fullWidth disabled={disabled}
            onChange={(e) => onDiscountChange(e.target.value)}
            helperText="Applied before tax."
          />
          {onTaxChange && (
            <TextField
              label={`${taxLabel} %`} value={taxPercent} type="number" fullWidth
              disabled={disabled}
              onChange={(e) => onTaxChange(e.target.value)}
            />
          )}
        </Stack>
      )}
      <Divider />
      <Box>
        {row('Subtotal', money(subtotal))}
        {discountValue > 0 && row('Discount', `- ${money(discountValue)}`)}
        {Number(taxPercent) > 0 && row(`${taxLabel} at ${taxPercent}%`, money(taxValue))}
        {row('Total', money(total), true)}
        {paid !== undefined && row('Paid', money(paid))}
        {balance !== undefined && row('Balance due', money(balance), true)}
      </Box>
    </Stack>
  )
}
