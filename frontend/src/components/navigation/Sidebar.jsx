import { NavLink } from 'react-router'
import { Leaf, X } from 'lucide-react'
import { NAVIGATION_BY_ROLE } from '../../config/navigation'

function Sidebar({ role, isOpen, onClose }) {
  const navigation = NAVIGATION_BY_ROLE[role] ?? []

  return (
    <>
      {isOpen && (
        <button
          type="button"
          aria-label="Close navigation overlay"
          onClick={onClose}
          className="fixed inset-0 z-40 bg-slate-950/40 md:hidden"
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-50 flex w-72 flex-col border-r border-slate-200 bg-white transition-transform duration-200 md:static md:translate-x-0 ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-20 items-center justify-between border-b border-slate-100 px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-green-700 text-white">
              <Leaf size={22} />
            </div>

            <div>
              <h1 className="font-bold tracking-tight text-green-950">
                Partner LiveFarms
              </h1>
              <p className="text-xs text-slate-500">
                Livestock Infrastructure
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close navigation"
            className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 md:hidden"
          >
            <X size={20} />
          </button>
        </div>

        <div className="px-5 pt-7">
          <p className="mb-3 px-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
            Workspace
          </p>

          <nav className="space-y-1">
            {navigation.map((item) => {
              const Icon = item.icon

              return (
                <NavLink
                  key={item.path}
                  to={item.path}
                  end={item.path === '/dashboard'}
                  onClick={onClose}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-lg px-3 py-3 text-sm font-medium transition-colors ${
                      isActive
                        ? 'bg-green-50 text-green-800'
                        : 'text-slate-600 hover:bg-slate-50 hover:text-green-800'
                    }`
                  }
                >
                  <Icon size={19} strokeWidth={1.8} />
                  {item.label}
                </NavLink>
              )
            })}
          </nav>
        </div>

        <div className="mt-auto border-t border-slate-100 p-5">
          <p className="text-xs text-slate-400">
            Partner LiveFarms
          </p>
          <p className="mt-1 text-xs font-medium text-slate-600">
            Platform preview
          </p>
        </div>
      </aside>
    </>
  )
}

export default Sidebar