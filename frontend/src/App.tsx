import { Box, CircularProgress, Stack, Typography } from '@mui/material'
import { Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './auth/AuthContext'
import { AppLayout } from './components/AppLayout'
import { Logo } from './components/Logo'
import { LoginPage } from './pages/LoginPage'
import { SetupPage } from './pages/SetupPage'
import { BackendDownPage } from './pages/BackendDownPage'
import { DashboardPage } from './pages/DashboardPage'
import { CustomersPage } from './pages/CustomersPage'
import { CustomerDetailPage } from './pages/CustomerDetailPage'
import { VehiclesPage } from './pages/VehiclesPage'
import { VehicleDetailPage } from './pages/VehicleDetailPage'
import { JobCardsPage } from './pages/JobCardsPage'
import { JobCardDetailPage } from './pages/JobCardDetailPage'
import { BookingsPage } from './pages/BookingsPage'
import { QuotationsPage } from './pages/QuotationsPage'
import { QuotationDetailPage } from './pages/QuotationDetailPage'
import { InvoicesPage } from './pages/InvoicesPage'
import { InvoiceDetailPage } from './pages/InvoiceDetailPage'
import { PaymentsPage } from './pages/PaymentsPage'
import { InventoryPage } from './pages/InventoryPage'
import { SuppliersPage } from './pages/SuppliersPage'
import { PurchasesPage } from './pages/PurchasesPage'
import { EmployeesPage } from './pages/EmployeesPage'
import { AttendancePage } from './pages/AttendancePage'
import { ExpensesPage } from './pages/ExpensesPage'
import { ServicesPage } from './pages/ServicesPage'
import { ReportsPage } from './pages/ReportsPage'
import { MarketingPage } from './pages/MarketingPage'
import { SettingsPage } from './pages/SettingsPage'
import { UsersPage } from './pages/UsersPage'
import { AuditPage } from './pages/AuditPage'
import { BackupPage } from './pages/BackupPage'
import { ChangePasswordDialog } from './components/ChangePasswordDialog'

function Splash() {
  return (
    <Box sx={{
      minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center',
    }}>
      <Stack spacing={3} alignItems="center">
        <Logo size={58} showText={false} />
        <CircularProgress size={26} />
        <Typography variant="body2" color="text.secondary">Starting TorqueBay</Typography>
      </Stack>
    </Box>
  )
}

export default function App() {
  const { loading, user, setupRequired, backendDown, refreshSession } = useAuth()

  if (loading) return <Splash />
  if (backendDown) return <BackendDownPage onRetry={() => window.location.reload()} />
  if (setupRequired) return <SetupPage />
  if (!user) {
    return (
      <Routes>
        <Route path="*" element={<LoginPage />} />
      </Routes>
    )
  }

  return (
    <>
      <AppLayout>
        <Routes>
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/login" element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<DashboardPage />} />

          <Route path="/customers" element={<CustomersPage />} />
          <Route path="/customers/:id" element={<CustomerDetailPage />} />
          <Route path="/vehicles" element={<VehiclesPage />} />
          <Route path="/vehicles/:id" element={<VehicleDetailPage />} />

          <Route path="/job-cards" element={<JobCardsPage />} />
          <Route path="/job-cards/:id" element={<JobCardDetailPage />} />
          <Route path="/bookings" element={<BookingsPage />} />

          <Route path="/quotations" element={<QuotationsPage />} />
          <Route path="/quotations/:id" element={<QuotationDetailPage />} />
          <Route path="/invoices" element={<InvoicesPage />} />
          <Route path="/invoices/:id" element={<InvoiceDetailPage />} />
          <Route path="/payments" element={<PaymentsPage />} />

          <Route path="/inventory" element={<InventoryPage />} />
          <Route path="/suppliers" element={<SuppliersPage />} />
          <Route path="/purchases" element={<PurchasesPage />} />

          <Route path="/employees" element={<EmployeesPage />} />
          <Route path="/attendance" element={<AttendancePage />} />

          <Route path="/expenses" element={<ExpensesPage />} />
          <Route path="/reports" element={<ReportsPage />} />
          <Route path="/marketing" element={<MarketingPage />} />

          <Route path="/services" element={<ServicesPage />} />
          <Route path="/users" element={<UsersPage />} />
          <Route path="/backup" element={<BackupPage />} />
          <Route path="/audit" element={<AuditPage />} />
          <Route path="/settings" element={<SettingsPage />} />

          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </AppLayout>

      {/* An administrator can force a password change; this blocks until it is done. */}
      <ChangePasswordDialog
        open={Boolean(user.mustChangePassword)}
        forced
        onClose={() => refreshSession()}
      />
    </>
  )
}
