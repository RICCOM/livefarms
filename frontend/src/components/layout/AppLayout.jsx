import { useState } from 'react'
import { Outlet } from 'react-router'
import { PREVIEW_ROLE } from '../../config/navigation'
import Sidebar from '../navigation/Sidebar'
import Topbar from './Topbar'

function AppLayout() {
  const [isSidebarOpen, setIsSidebarOpen] = useState(false)

  return (
    <div className="flex min-h-screen bg-slate-50">
      <Sidebar
        role={PREVIEW_ROLE}
        isOpen={isSidebarOpen}
        onClose={() => setIsSidebarOpen(false)}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <Topbar
          role={PREVIEW_ROLE}
          onMenuClick={() => setIsSidebarOpen(true)}
        />

        <main className="flex-1 p-5 sm:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

export default AppLayout