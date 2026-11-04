import DashboardIcon from '@mui/icons-material/SpaceDashboardOutlined'
import BuildIcon from '@mui/icons-material/HandymanOutlined'
import EventIcon from '@mui/icons-material/EventAvailableOutlined'
import PeopleIcon from '@mui/icons-material/PeopleAltOutlined'
import CarIcon from '@mui/icons-material/DirectionsCarFilledOutlined'
import RequestIcon from '@mui/icons-material/RequestQuoteOutlined'
import ReceiptIcon from '@mui/icons-material/ReceiptLongOutlined'
import PaymentsIcon from '@mui/icons-material/PaymentsOutlined'
import InventoryIcon from '@mui/icons-material/Inventory2Outlined'
import ShippingIcon from '@mui/icons-material/LocalShippingOutlined'
import ShoppingIcon from '@mui/icons-material/ShoppingCartOutlined'
import BadgeIcon from '@mui/icons-material/BadgeOutlined'
import FactCheckIcon from '@mui/icons-material/FactCheckOutlined'
import WalletIcon from '@mui/icons-material/AccountBalanceWalletOutlined'
import InsightsIcon from '@mui/icons-material/InsightsOutlined'
import CampaignIcon from '@mui/icons-material/CampaignOutlined'
import ListIcon from '@mui/icons-material/FormatListBulletedOutlined'
import AdminIcon from '@mui/icons-material/AdminPanelSettingsOutlined'
import BackupIcon from '@mui/icons-material/CloudSyncOutlined'
import HistoryIcon from '@mui/icons-material/HistoryOutlined'
import SettingsIcon from '@mui/icons-material/SettingsOutlined'
import type { SvgIconProps } from '@mui/material'

const ICONS: Record<string, React.ComponentType<SvgIconProps>> = {
  dashboard: DashboardIcon,
  build: BuildIcon,
  event: EventIcon,
  people: PeopleIcon,
  car: CarIcon,
  request: RequestIcon,
  receipt: ReceiptIcon,
  payments: PaymentsIcon,
  inventory: InventoryIcon,
  local_shipping: ShippingIcon,
  shopping: ShoppingIcon,
  badge: BadgeIcon,
  fact_check: FactCheckIcon,
  wallet: WalletIcon,
  insights: InsightsIcon,
  campaign: CampaignIcon,
  list: ListIcon,
  admin: AdminIcon,
  backup: BackupIcon,
  history: HistoryIcon,
  settings: SettingsIcon,
}

export function NavIcon({ name, ...props }: { name: string } & SvgIconProps) {
  const Component = ICONS[name] ?? DashboardIcon
  return <Component {...props} />
}
