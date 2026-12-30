import { LogOut, Menu } from 'lucide-react'

function Topbar({ role, user, onLogout, onMenuClick }) {
  const roleContent = {
    farmer: {
      title: 'Farmer workspace',
      description: 'Manage your livestock and farm hosting activities',
    },
    manager: {
      title: 'Farm manager workspace',
      description: 'Coordinate assigned farms and hosted livestock care',
    },
    admin: {
      title: 'Administrator workspace',
      description: 'Oversee Partner LiveFarms operations',
    },
  }

  const currentRole = roleContent[role] ?? {
    title: 'Workspace',
    description: 'Livestock Hosting Services',
  }

  const fullName = [
    user?.first_name,
    user?.last_name,
  ].filter(Boolean).join(' ') || 'User'

  const initials = [
    user?.first_name?.[0],
    user?.last_name?.[0],
  ].filter(Boolean).join('').toUpperCase() || 'U'

  return (
    <header className="flex min-h-20 items-center justify-between border-b border-slate-200 bg-white px-5 py-3 sm:px-8">
      <div className="flex items-center gap-4">
        <button
          type="button"
          onClick={onMenuClick}
          aria-label="Open navigation"
          className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 md:hidden"
        >
          <Menu size={22} />
        </button>

        <div>
          <h2 className="text-sm font-semibold text-slate-800">
            {currentRole.title}
          </h2>

          <p className="mt-1 text-xs text-slate-500">
            {currentRole.description}
          </p>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <div className="hidden text-right sm:block">
          <p className="text-sm font-medium text-slate-800">
            {fullName}
          </p>
          <p className="text-xs text-slate-500">
            {user?.email}
          </p>
        </div>

        <div
          className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-green-100 text-sm font-semibold text-green-800"
          aria-label={`User initials: ${initials}`}
        >
          {initials}
        </div>

        <button
          type="button"
          onClick={onLogout}
          className="flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium text-slate-600 transition hover:bg-red-50 hover:text-red-700"
          aria-label="Sign out"
          title="Sign out"
        >
          <LogOut size={18} />
          <span className="hidden sm:inline">Sign out</span>
        </button>
      </div>
    </header>
  )
}

export default Topbar