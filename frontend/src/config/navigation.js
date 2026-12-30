import {
  LayoutDashboard,
  Sprout,
  Beef,
  ClipboardList,
  HeartPulse,
  Wallet,
  Users,
  BarChart3,
  Settings,
} from 'lucide-react'

export const NAVIGATION_BY_ROLE = {
  farmer: [
    { label: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
    { label: 'Find Hosting Farms', path: '/farms', icon: Sprout },
    { label: 'My Livestock', path: '/livestock', icon: Beef },
    { label: 'Hosting Requests', path: '/boarding', icon: ClipboardList },
    { label: 'Investments', path: '/investments', icon: Wallet },
    { label: 'Settings', path: '/settings', icon: Settings },
  ],

  manager: [
    { label: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
    { label: 'Assigned Farms', path: '/farms', icon: Sprout },
    { label: 'Hosted Livestock', path: '/livestock', icon: Beef },
    { label: 'Animal Care', path: '/animal-care', icon: HeartPulse },
    { label: 'Boarding Requests', path: '/boarding', icon: ClipboardList },
    { label: 'Settings', path: '/settings', icon: Settings },
  ],

  admin: [
    { label: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
    { label: 'Users', path: '/users', icon: Users },
    { label: 'Farms', path: '/farms', icon: Sprout },
    { label: 'Livestock', path: '/livestock', icon: Beef },
    { label: 'Boarding Oversight', path: '/boarding', icon: ClipboardList },
    { label: 'Reports', path: '/reports', icon: BarChart3 },
    { label: 'Settings', path: '/settings', icon: Settings },
  ],
}

export function normalizeRole(role) {
  const roleMap = {
    farmer: 'farmer',
    farm_manager: 'manager',
    manager: 'manager',
    admin: 'admin',
  }

  return roleMap[role] ?? null
}