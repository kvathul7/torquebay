/** Shapes returned by the backend. Kept deliberately close to the Java records. */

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

export type LeaveStatus = 'PENDING' | 'APPROVED' | 'REJECTED'

export interface LeaveRequest {
  id: number
  employeeId: number
  fromDate: string
  toDate: string
  reason?: string
  status: LeaveStatus
  decidedBy?: string
  decidedAt?: string
  createdAt: string
}

export interface SalaryAdvance {
  id: number
  employeeId: number
  amount: number
  advanceDate: string
  settled: boolean
  notes?: string
}

export interface Incentive {
  id: number
  employeeId: number
  amount: number
  incentiveDate: string
  reason?: string
}
