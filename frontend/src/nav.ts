import type { Permissions } from './api/types'

export interface NavItem {
  label: string
  path: string
  icon: string
  permission?: keyof Permissions
  group: string
  /** Keyboard shortcut digit, e.g. 1 means Ctrl+1. */
  shortcut?: string
}

/**
 * The single source of truth for navigation. Each entry names the permission
 * that reveals it, so a STAFF login simply never sees the money sections.
 */
export const NAV: NavItem[] = [
  { group: 'Workshop', label: 'Dashboard',   path: '/dashboard',  icon: 'dashboard', shortcut: '1' },
  { group: 'Workshop', label: 'Job Cards',   path: '/job-cards',  icon: 'build',     shortcut: '2' },
  { group: 'Workshop', label: 'Bookings',    path: '/bookings',   icon: 'event',     shortcut: '3',
    permission: 'manageJobCards' },

  { group: 'Customers', label: 'Customers',  path: '/customers',  icon: 'people',    shortcut: '4' },
  { group: 'Customers', label: 'Vehicles',   path: '/vehicles',   icon: 'car' },

  { group: 'Billing', label: 'Quotations',   path: '/quotations', icon: 'request',   shortcut: '5',
    permission: 'manageQuotations' },
  { group: 'Billing', label: 'Invoices',     path: '/invoices',   icon: 'receipt',   shortcut: '6',
    permission: 'manageInvoices' },
  { group: 'Billing', label: 'Payments',     path: '/payments',   icon: 'payments',
    permission: 'recordPayments' },

  { group: 'Stock', label: 'Inventory',      path: '/inventory',  icon: 'inventory', shortcut: '7',
    permission: 'manageInventory' },
  { group: 'Stock', label: 'Suppliers',      path: '/suppliers',  icon: 'local_shipping',
    permission: 'manageSuppliers' },
  { group: 'Stock', label: 'Purchases',      path: '/purchases',  icon: 'shopping',
    permission: 'manageSuppliers' },

  { group: 'Team', label: 'Employees',       path: '/employees',  icon: 'badge',
    permission: 'manageEmployees' },
  { group: 'Team', label: 'Attendance',      path: '/attendance', icon: 'fact_check',
    permission: 'manageJobCards' },

  { group: 'Business', label: 'Expenses',    path: '/expenses',   icon: 'wallet',
    permission: 'manageExpenses' },
  { group: 'Business', label: 'Reports',     path: '/reports',    icon: 'insights',  shortcut: '8',
    permission: 'viewReports' },
  { group: 'Business', label: 'Marketing',   path: '/marketing',  icon: 'campaign',
    permission: 'viewReports' },

  { group: 'Setup', label: 'Services',       path: '/services',   icon: 'list',
    permission: 'manageSettings' },
  { group: 'Setup', label: 'Users',          path: '/users',      icon: 'admin',
    permission: 'manageUsers' },
  { group: 'Setup', label: 'Backup',         path: '/backup',     icon: 'backup',
    permission: 'manageBackups' },
  { group: 'Setup', label: 'Audit Log',      path: '/audit',      icon: 'history',
    permission: 'viewAudit' },
  { group: 'Setup', label: 'Settings',       path: '/settings',   icon: 'settings', shortcut: '9',
    permission: 'manageSettings' },
]

export const NAV_GROUPS = ['Workshop', 'Customers', 'Billing', 'Stock', 'Team', 'Business', 'Setup']
