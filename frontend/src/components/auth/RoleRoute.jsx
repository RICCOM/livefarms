
import { Navigate, Outlet } from 'react-router'
import { useAuth } from '../../context/useAuth'
import { normalizeRole } from '../../config/navigation'

function RoleRoute({ allowedRoles }) {
  const { user } = useAuth()
  const role = normalizeRole(user?.role)

  if (!role) {
    return (
      <section className="flex min-h-[60vh] items-center justify-center">
        <div className="max-w-md rounded-xl border border-slate-200 bg-white p-8 text-center shadow-sm">
          <h1 className="text-xl font-semibold text-slate-900">
            Access unavailable
          </h1>

          <p className="mt-2 text-sm text-slate-600">
            Your account does not have a recognized platform role.
            Please contact the platform administrator.
          </p>
        </div>
      </section>
    )
  }

  if (!allowedRoles.includes(role)) {
    return <Navigate to="/dashboard" replace />
  }

  return <Outlet />
}

export default RoleRoute
