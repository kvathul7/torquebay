"""Scaffolds the React/TypeScript core: config, theme, API client, auth, shared components."""
import os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent / "frontend"

FILES = {}

# ----------------------------------------------------------------- build config

FILES["vite.config.ts"] = '''import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

/**
 * The production bundle is served by Spring Boot from the same origin as the
 * API, so the session cookie just works and there is no CORS surface. In
 * development Vite proxies /api to the backend to reproduce that exactly.
 */
export default defineConfig({
  plugins: [react()],
  base: '/',
  server: {
    port: 5173,
    strictPort: true,
    host: '127.0.0.1',
    proxy: {
      '/api': {
        target: process.env.BACKEND_URL || 'http://127.0.0.1:8713',
        changeOrigin: false,
      },
    },
  },
  build: {
    outDir: 'dist',
    sourcemap: false,
    chunkSizeWarningLimit: 1400,
    rollupOptions: {
      output: {
        manualChunks: {
          react: ['react', 'react-dom', 'react-router-dom'],
          mui: ['@mui/material', '@mui/icons-material'],
          charts: ['chart.js', 'react-chartjs-2'],
        },
      },
    },
  },
})
'''

FILES["tsconfig.json"] = '''{
  "files": [],
  "references": [{ "path": "./tsconfig.app.json" }, { "path": "./tsconfig.node.json" }]
}
'''

FILES["tsconfig.app.json"] = '''{
  "compilerOptions": {
    "target": "ES2022",
    "useDefineForClassFields": true,
    "lib": ["ES2022", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "moduleDetection": "force",
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,
    "tsBuildInfoFile": "./node_modules/.tmp/tsconfig.app.tsbuildinfo"
  },
  "include": ["src"]
}
'''

FILES["tsconfig.node.json"] = '''{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["ES2023"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "isolatedModules": true,
    "moduleDetection": "force",
    "noEmit": true,
    "strict": true,
    "types": ["node"],
    "tsBuildInfoFile": "./node_modules/.tmp/tsconfig.node.tsbuildinfo"
  },
  "include": ["vite.config.ts"]
}
'''

FILES["index.html"] = '''<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta http-equiv="Content-Security-Policy"
          content="default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self'; object-src 'none'; frame-src 'self' blob:;" />
    <title>TorqueBay</title>
    <link rel="icon" type="image/svg+xml" href="/logo.svg" />
    <style>
      /* Painted before React mounts so the window never flashes white. */
      html, body, #root { height: 100%; margin: 0; background: #0E1013; }
      #boot {
        position: fixed; inset: 0; display: flex; align-items: center;
        justify-content: center; flex-direction: column; gap: 18px;
        font-family: 'Segoe UI', system-ui, sans-serif; color: #8A929E;
      }
      #boot .mark { width: 54px; height: 54px; border-radius: 14px;
        background: linear-gradient(135deg, #FF6B1A, #FF9152);
        display: flex; align-items: center; justify-content: center;
        font-weight: 800; font-size: 26px; color: #0E1013; }
      #boot .bar { width: 160px; height: 3px; border-radius: 2px;
        background: #22262D; overflow: hidden; }
      #boot .bar i { display: block; width: 40%; height: 100%; background: #FF6B1A;
        animation: slide 1.1s ease-in-out infinite; }
      @keyframes slide { 0% { margin-left: -40%; } 100% { margin-left: 100%; } }
    </style>
  </head>
  <body>
    <div id="root">
      <div id="boot">
        <div class="mark">SL</div>
        <div>Starting TorqueBay</div>
        <div class="bar"><i></i></div>
      </div>
    </div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
'''

# ------------------------------------------------------------------- the logo

FILES["public/logo.svg"] = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <linearGradient id="slg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#FF8A3D"/>
      <stop offset="1" stop-color="#FF5A00"/>
    </linearGradient>
  </defs>
  <rect width="128" height="128" rx="28" fill="#15181D"/>
  <!-- speed lines running under the car -->
  <rect x="14" y="58" width="100" height="7" rx="3.5" fill="url(#slg)"/>
  <rect x="14" y="72" width="64" height="5" rx="2.5" fill="url(#slg)" opacity="0.55"/>
  <rect x="14" y="83" width="38" height="4" rx="2" fill="url(#slg)" opacity="0.3"/>
  <!-- stylised car silhouette above the line -->
  <path d="M22 50 L34 32 Q37 28 42 28 L78 28 Q84 28 88 33 L100 50 Z"
        fill="none" stroke="#F2F4F7" stroke-width="5" stroke-linejoin="round"/>
  <circle cx="42" cy="50" r="6" fill="#F2F4F7"/>
  <circle cx="86" cy="50" r="6" fill="#F2F4F7"/>
</svg>
'''

# ------------------------------------------------------------------ entry point

FILES["src/main.tsx"] = '''import React from 'react'
import ReactDOM from 'react-dom/client'
import { CssBaseline, ThemeProvider } from '@mui/material'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import { garageTheme } from './theme'
import { AuthProvider } from './auth/AuthContext'
import { ToastProvider } from './components/ToastProvider'

const boot = document.getElementById('boot')
if (boot) boot.remove()

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <ThemeProvider theme={garageTheme}>
      <CssBaseline />
      <ToastProvider>
        <BrowserRouter>
          <AuthProvider>
            <App />
          </AuthProvider>
        </BrowserRouter>
      </ToastProvider>
    </ThemeProvider>
  </React.StrictMode>,
)
'''

# ----------------------------------------------------------------------- theme

FILES["src/theme.ts"] = '''import { createTheme } from '@mui/material/styles'

/**
 * Premium automotive workshop palette: dark charcoal ground, light grey type,
 * a single orange accent used only for things that matter (money, primary
 * actions, active navigation).
 */
export const ACCENT = '#FF6B1A'

export const garageTheme = createTheme({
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
'''

# ------------------------------------------------------------------ API client

FILES["src/api/client.ts"] = '''import axios, { AxiosError } from 'axios'

/**
 * Same-origin API client. In production Spring Boot serves both this bundle and
 * /api, so relative URLs and the session cookie need no configuration at all.
 */
export const api = axios.create({
  baseURL: '/api',
  withCredentials: true,
  timeout: 60000,
  headers: { Accept: 'application/json' },
})

export interface ApiErrorBody {
  status?: number
  error?: string
  message?: string
  path?: string
  fields?: Record<string, string>
}

/** Everything the UI needs to show about a failure, in one shape. */
export class AppError extends Error {
  code: string
  status: number
  fields?: Record<string, string>

  constructor(message: string, code: string, status: number, fields?: Record<string, string>) {
    super(message)
    this.code = code
    this.status = status
    this.fields = fields
  }
}

/** Listeners notified when the server says the session has gone. */
type UnauthorizedHandler = () => void
let onUnauthorized: UnauthorizedHandler | null = null
export function setUnauthorizedHandler(handler: UnauthorizedHandler | null) {
  onUnauthorized = handler
}

api.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ApiErrorBody>) => {
    // The backend is a child process on loopback; a transport failure means it
    // has stopped, which is worth saying plainly rather than "Network Error".
    if (!error.response) {
      return Promise.reject(new AppError(
        'The TorqueBay service is not responding. If this persists, close the ' +
        'application and open it again.',
        'BACKEND_UNREACHABLE', 0))
    }

    const { status, data } = error.response
    const code = data?.error || 'ERROR'
    const message = data?.message || defaultMessage(status)

    if (status === 401 && code === 'UNAUTHENTICATED') {
      onUnauthorized?.()
    }
    return Promise.reject(new AppError(message, code, status, data?.fields))
  },
)

function defaultMessage(status: number): string {
  switch (status) {
    case 400: return 'That request could not be processed. Please check the details.'
    case 401: return 'Please sign in to continue.'
    case 403: return 'Your role does not permit this action.'
    case 404: return 'That record could not be found.'
    case 409: return 'That action conflicts with the current data.'
    case 413: return 'That file is too large.'
    default:  return 'Something went wrong. Please try again.'
  }
}

export function errorMessage(e: unknown): string {
  if (e instanceof AppError) return e.message
  if (e instanceof Error) return e.message
  return 'Something went wrong.'
}

/** Opens a generated PDF or CSV in a new window without leaving the app. */
export async function openDocument(path: string, filename?: string) {
  const response = await api.get(path, { responseType: 'blob' })
  const blob = new Blob([response.data], {
    type: response.headers['content-type'] || 'application/octet-stream',
  })
  const url = URL.createObjectURL(blob)
  if (filename) {
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    document.body.appendChild(a)
    a.click()
    a.remove()
  } else {
    window.open(url, '_blank', 'noopener')
  }
  // Give the viewer time to read the blob before revoking it.
  setTimeout(() => URL.revokeObjectURL(url), 60000)
}
'''

FILES["src/api/types.ts"] = '''/** Shapes returned by the backend. Kept deliberately close to the Java records. */

export type Role = 'ADMIN' | 'MANAGER' | 'STAFF'

export type JobStatus =
  | 'BOOKED' | 'VEHICLE_RECEIVED' | 'IN_PROGRESS' | 'WAITING_FOR_PARTS'
  | 'QUALITY_CHECK' | 'READY_FOR_DELIVERY' | 'DELIVERED' | 'CANCELLED'

export type QuotationStatus =
  'DRAFT' | 'SENT' | 'APPROVED' | 'REJECTED' | 'CONVERTED' | 'EXPIRED'

export type InvoiceStatus = 'UNPAID' | 'PARTIALLY_PAID' | 'PAID' | 'CANCELLED'

export type PaymentMode = 'CASH' | 'UPI' | 'CARD' | 'BANK_TRANSFER' | 'CHEQUE' | 'OTHER'

export type LineItemType = 'SERVICE' | 'PART' | 'LABOUR' | 'OTHER'

export type StockMovementType =
  'OPENING' | 'PURCHASE' | 'CONSUMPTION' | 'RETURN' | 'DAMAGE' | 'ADJUSTMENT'

export type BookingStatus =
  'NEW' | 'CONTACTED' | 'SCHEDULED' | 'CONVERTED' | 'CANCELLED' | 'NO_SHOW'

export type AttendanceStatus = 'PRESENT' | 'ABSENT' | 'HALF_DAY' | 'LEAVE' | 'HOLIDAY'

export type PhotoType = 'BEFORE' | 'AFTER' | 'PROGRESS' | 'DOCUMENT'

export type ExpenseCategoryCode =
  | 'RENT' | 'ELECTRICITY' | 'PURCHASES' | 'SALARIES' | 'MAINTENANCE'
  | 'MARKETING' | 'TRANSPORT' | 'CONSUMABLES' | 'OTHER'

export type TemplateType =
  | 'INSTAGRAM_CAPTION' | 'WHATSAPP_QUOTE' | 'WHATSAPP_STATUS'
  | 'REVIEW_REQUEST' | 'FOLLOW_UP'

export interface Permissions {
  viewDashboard: boolean
  manageCustomers: boolean
  viewCustomers: boolean
  manageJobCards: boolean
  updateAssignedJobs: boolean
  manageQuotations: boolean
  manageInvoices: boolean
  recordPayments: boolean
  manageInventory: boolean
  consumeStock: boolean
  manageSuppliers: boolean
  viewReports: boolean
  manageEmployees: boolean
  manageExpenses: boolean
  manageUsers: boolean
  manageSettings: boolean
  manageBackups: boolean
  viewAudit: boolean
  deleteFinancialRecords: boolean
}

export interface SessionUser {
  authenticated: boolean
  userId: number
  username: string
  fullName: string
  role: Role
  mustChangePassword: boolean
  permissions: Permissions
}

export interface Customer {
  id: number
  name: string
  phone: string
  altPhone?: string
  email?: string
  address?: string
  city?: string
  enquirySource?: string
  notes?: string
  createdAt?: string
  updatedAt?: string
}

export interface Vehicle {
  id: number
  customerId: number
  registrationNo: string
  brand?: string
  model?: string
  color?: string
  yearOfManufacture?: number
  vin?: string
  notes?: string
  createdAt?: string
}

export interface ServiceCatalogItem {
  id: number
  name: string
  category?: string
  description?: string
  defaultPrice: number
  unit: string
  active: boolean
}

export interface Product {
  id: number
  sku: string
  name: string
  category?: string
  unit: string
  purchasePrice: number
  sellingPrice: number
  stockQuantity: number
  reorderLevel: number
  supplierId?: number
  hsnCode?: string
  active: boolean
}

export interface StockMovement {
  id: number
  productId: number
  movementType: StockMovementType
  quantity: number
  unitCost: number
  balanceAfter: number
  jobCardId?: number
  purchaseId?: number
  notes?: string
  createdBy?: string
  createdAt: string
}

export interface Supplier {
  id: number
  name: string
  contactPerson?: string
  phone?: string
  email?: string
  address?: string
  gstNo?: string
  notes?: string
  active: boolean
}

export interface Purchase {
  id: number
  purchaseNumber: string
  supplierId: number
  purchaseDate: string
  supplierBillNo?: string
  subtotal: number
  taxAmount: number
  total: number
  amountPaid: number
  balanceDue: number
  notes?: string
}

export interface Employee {
  id: number
  employeeCode: string
  name: string
  phone?: string
  designation?: string
  joinDate?: string
  monthlySalary: number
  commissionPercent: number
  address?: string
  notes?: string
  active: boolean
}

export interface Booking {
  id: number
  customerId?: number
  customerName: string
  phone: string
  vehicleInfo?: string
  serviceInterest?: string
  enquirySource?: string
  preferredDate?: string
  preferredSlot?: string
  status: BookingStatus
  notes?: string
  followUpDate?: string
  convertedJobCardId?: number
  createdAt: string
}

export interface JobCard {
  id: number
  jobNumber: string
  customerId: number
  vehicleId: number
  bookingId?: number
  description?: string
  status: JobStatus
  estimatedPrice: number
  promisedDate?: string
  receivedAt?: string
  deliveredAt?: string
  progressPercent: number
  customerApproved: boolean
  customerApprovalNote?: string
  approvedAt?: string
  odometerReading?: number
  createdBy?: string
  createdAt: string
}

export interface JobCardSummary {
  jobCard: JobCard
  customerName: string
  customerPhone: string
  registrationNo: string
  vehicleDescription: string
  serviceCount: number
  photoCount: number
  invoiced: boolean
  delayed: boolean
}

export interface JobCardServiceLine {
  id: number
  jobCardId: number
  serviceId?: number
  description: string
  quantity: number
  unitPrice: number
  lineTotal: number
  completed: boolean
}

export interface AssignedEmployee {
  id: number
  employeeId: number
  employeeName: string
  employeeCode: string
  roleInJob?: string
  commissionAmount: number
}

export interface JobPhoto {
  id: number
  jobCardId: number
  photoType: PhotoType
  fileName: string
  originalName?: string
  contentType?: string
  sizeBytes: number
  caption?: string
  createdAt: string
}

export interface Payment {
  id: number
  receiptNumber: string
  invoiceId?: number
  customerId: number
  jobCardId?: number
  amount: number
  paymentMode: PaymentMode
  paymentDate: string
  referenceNo?: string
  advance: boolean
  notes?: string
  createdBy?: string
}

export interface JobCardDetail {
  jobCard: JobCard
  customer: Customer
  vehicle: Vehicle
  services: JobCardServiceLine[]
  assignedEmployees: AssignedEmployee[]
  photos: JobPhoto[]
  partsUsed: StockMovement[]
  advances: Payment[]
  servicesTotal: number
  partsCost: number
  advanceReceived: number
  allowedNextStatuses: JobStatus[]
  invoiceId?: number
  invoiceNumber?: string
}

export interface DocumentItem {
  id: number
  itemType: LineItemType
  productId?: number
  serviceId?: number
  description: string
  quantity: number
  unitPrice: number
  lineTotal: number
  sortOrder: number
}

export interface Quotation {
  id: number
  quotationNumber: string
  customerId: number
  vehicleId?: number
  jobCardId?: number
  status: QuotationStatus
  quoteDate: string
  validUntil?: string
  subtotal: number
  discountAmount: number
  taxPercent: number
  taxAmount: number
  total: number
  notes?: string
  terms?: string
}

export interface QuotationSummary {
  quotation: Quotation
  customerName: string
  registrationNo: string
  itemCount: number
}

export interface QuotationDetail {
  quotation: Quotation
  customer: Customer
  vehicle?: Vehicle
  items: DocumentItem[]
  editable: boolean
  convertible: boolean
}

export interface Invoice {
  id: number
  invoiceNumber: string
  customerId: number
  vehicleId?: number
  jobCardId?: number
  quotationId?: number
  status: InvoiceStatus
  invoiceDate: string
  dueDate?: string
  subtotal: number
  discountAmount: number
  taxPercent: number
  taxAmount: number
  total: number
  amountPaid: number
  balanceDue: number
  costOfParts: number
  stockDeducted: boolean
  notes?: string
}

export interface InvoiceSummary {
  invoice: Invoice
  customerName: string
  registrationNo: string
  jobNumber: string
  itemCount: number
}

export interface InvoiceDetail {
  invoice: Invoice
  customer: Customer
  vehicle?: Vehicle
  jobCard?: JobCard
  items: DocumentItem[]
  payments: Payment[]
  partsTotal: number
  labourTotal: number
  estimatedProfit: number
  editable: boolean
  cancellable: boolean
}

export interface Expense {
  id: number
  category: ExpenseCategoryCode
  expenseDate: string
  amount: number
  description?: string
  paidTo?: string
  paymentMode?: PaymentMode
  referenceNo?: string
  employeeId?: number
}

export interface DashboardCounters {
  bookingsToday: number
  activeJobs: number
  completedToday: number
  completedThisMonth: number
  delayedJobs: number
  readyForDelivery: number
  waitingForParts: number
  newCustomersThisMonth: number
  lowStockItems: number
  pendingFollowUps: number
}

export interface DashboardMoney {
  revenueToday: number
  revenueThisMonth: number
  revenueThisYear: number
  collectedToday: number
  collectedThisMonth: number
  pendingPayments: number
  expensesThisMonth: number
  partsCostThisMonth: number
  estimatedProfitThisMonth: number
  supplierOutstanding: number
  inventoryValue: number
}

export interface RevenuePoint {
  label: string
  date: string
  revenue: number
  collected: number
  expenses: number
}

export interface StatusCount {
  status: JobStatus
  label: string
  count: number
}

export interface AuditLog {
  id: number
  username?: string
  action: string
  entityType?: string
  entityId?: string
  details?: string
  createdAt: string
}

export interface DashboardSnapshot {
  today: string
  counters: DashboardCounters
  money: DashboardMoney
  lowStock: Product[]
  todaysBookings: Booking[]
  followUpsDue: Booking[]
  activeJobs: JobCardSummary[]
  delayedJobs: JobCardSummary[]
  recentActivity: AuditLog[]
  revenueTrend: RevenuePoint[]
  jobsByStatus: StatusCount[]
}

export interface ReportDescriptor {
  key: string
  title: string
  description: string
  needsDateRange: boolean
}

export interface Report {
  key: string
  title: string
  subtitle?: string
  headers: string[]
  rows: string[][]
  numericColumns: number[]
  totals: string[]
  summary: Record<string, string>
}

export interface SettingsSummary {
  businessName: string
  currencySymbol: string
  dateFormat: string
  taxEnabled: boolean
  taxLabel: string
  defaultTaxPercent: number
  financialYearStart: string
  financialYearEnd: string
  dataDirectory: string
  nextInvoiceNumber: string
  nextJobNumber: string
  nextQuotationNumber: string
  nextReceiptNumber: string
}

export interface BackupFile {
  fileName: string
  sizeBytes: number
  createdAt: string
  automatic: boolean
}

export interface AppUser {
  id: number
  username: string
  fullName: string
  role: Role
  active: boolean
  mustChangePassword: boolean
  createdAt?: string
  lastLoginAt?: string
}

export interface MarketingTemplate {
  id: number
  name: string
  templateType: TemplateType
  body: string
  builtIn: boolean
}

export interface GeneratedCopy {
  templateName: string
  type: TemplateType
  text: string
}

export interface GalleryItem {
  jobCardId: number
  jobNumber: string
  vehicle: string
  services: string
  deliveredOn?: string
  before: JobPhoto[]
  after: JobPhoto[]
}

export interface ContentCalendarEntry {
  id: number
  scheduledDate: string
  channel: string
  title: string
  content?: string
  jobCardId?: number
  posted: boolean
}

export interface SalarySlip {
  employeeId: number
  employeeCode: string
  employeeName: string
  year: number
  month: number
  baseSalary: number
  daysPresent: number
  daysHalf: number
  daysAbsent: number
  daysLeave: number
  workingDays: number
  earnedSalary: number
  commission: number
  incentive: number
  advanceDeducted: number
  netPayable: number
}

export interface Attendance {
  id: number
  employeeId: number
  attendanceDate: string
  status: AttendanceStatus
  checkIn?: string
  checkOut?: string
  notes?: string
}

export interface SlotAvailability {
  slot: string
  booked: number
  capacity: number
  available: boolean
}

export interface DaySchedule {
  date: string
  slots: SlotAvailability[]
  totalBookings: number
}
'''


def main():
    for name, body in FILES.items():
        target = ROOT / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
    print("wrote %d files" % len(FILES))


if __name__ == "__main__":
    main()
