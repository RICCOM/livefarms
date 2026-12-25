import { Menu } from 'lucide-react'

function Topbar({ role, onMenuClick }) {
  const roleLabels = {
    farmer: 'Farmer workspace',
    manager: 'Farm manager workspace',
    admin: 'Administrator workspace',
  }

  return (
    <header className="flex h-20 items-center justify-between border-b border-slate-200 bg-white px-5 sm:px-8">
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
            {roleLabels[role] ?? 'Workspace'}
          </h2>
          <p className="mt-1 text-xs text-slate-500">
            Manage your livestock operations
          </p>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <span className="hidden rounded-full bg-green-50 px-3 py-1.5 text-xs font-medium capitalize text-green-800 sm:inline-flex">
          {role} preview
        </span>

        <div className="flex h-10 w-10 items-center justify-center rounded-full bg-green-100 text-sm font-semibold text-green-800">
          PL
        </div>
      </div>
    </header>
  )
}

export default Topbar