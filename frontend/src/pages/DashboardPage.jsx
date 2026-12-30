
import { useContext, useEffect, useState } from 'react'
import {
  Sprout,
  Beef,
  ClipboardList,
  RefreshCw,
} from 'lucide-react'

import { AuthContext } from '../context/AuthContext'
import { getDashboardData } from '../services/dashboardService'

function formatDate(value) {
  if (!value) return 'Date unavailable'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) {
    return 'Date unavailable'
  }

  return date.toLocaleDateString()
}

function formatStatus(status) {
  if (!status) return 'Unknown'

  return status.charAt(0).toUpperCase() + status.slice(1)
}

function DashboardPage() {
  const { token, user, isLoading: authLoading } = useContext(AuthContext)

  const [dashboard, setDashboard] = useState(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState('')
  const [retryCount, setRetryCount] = useState(0)

  const role = user?.role

  useEffect(() => {
  if (authLoading || !token || !role) {
    return undefined
  }

  let isMounted = true

  async function loadDashboard() {
    setIsLoading(true)
    setError('')

    try {
      const data = await getDashboardData(token, role)

      if (isMounted) {
        setDashboard(data)
      }
    } catch (err) {
      if (isMounted) {
        setError(err.message || 'Unable to load dashboard data.')
      }
    } finally {
      if (isMounted) {
        setIsLoading(false)
      }
    }
  }

  loadDashboard()

  return () => {
    isMounted = false
  }
}, [token, role, authLoading, retryCount])

  const metrics = role === 'farm_manager'
    ? [
        {
          label: 'Assigned Farms',
          value: dashboard?.metrics.farms,
          icon: Sprout,
          description: 'Farms assigned to you',
        },
        {
          label: 'Livestock',
          value: dashboard?.metrics.livestock,
          icon: Beef,
          description: 'Animals currently boarded at assigned farms',
        },
        {
          label: 'Active Boardings',
          value: dashboard?.metrics.boardings,
          icon: ClipboardList,
          description: 'Active boarding records at assigned farms',
        },
      ]
    : [
    {
      label: role === 'admin' ? 'All Livestock' : 'My Livestock',
      value: dashboard?.metrics.livestock,
      icon: Beef,
      description: 'Livestock records available to your account',
    },
    {
      label: role === 'admin'
        ? 'All Boarding Records'
        : 'Boarding Records',
      value: dashboard?.metrics.boardings,
      icon: ClipboardList,
      description: 'Boarding records available to your account',
    },
    ...(role === 'farmer'
      ? [
          {
            label: 'Available Hosting Farms',
            value: dashboard?.metrics.farms,
            icon: Sprout,
            description: 'Active farms with space for your livestock',
          },
        ]
      : []),
  ]

  if (authLoading) {
  return (
    <div className="mx-auto max-w-7xl py-12 text-center">
      <p className="text-sm text-slate-500">
        Checking your session...
      </p>
    </div>
  )
}

if (!token || !role) {
  return (
    <div className="mx-auto max-w-7xl py-12 text-center">
      <p className="text-sm font-medium text-red-700">
        Your session is unavailable.
      </p>
      <p className="mt-2 text-sm text-slate-500">
        Please sign in again to access the dashboard.
      </p>
    </div>
  )
}

if (isLoading) {
  return (
    <div className="mx-auto max-w-7xl py-12 text-center">
      <p className="text-sm text-slate-500">
        Loading dashboard...
      </p>
    </div>
  )
}

  return (
    <div className="mx-auto max-w-7xl space-y-8">
      <section>
        <p className="text-sm font-medium text-green-700">
          Overview
        </p>

        <h1 className="mt-2 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
          Welcome to Partner LiveFarms
        </h1>

        <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-500">
          Manage your farms, livestock and boarding services
          from one workspace.
        </p>
      </section>

      {error && (
        <section
          className="rounded-xl border border-red-200 bg-red-50 p-5"
          role="alert"
        >
          <p className="text-sm font-medium text-red-700">
            Unable to load dashboard
          </p>

          <p className="mt-1 text-sm text-red-600">
            {error}
          </p>

          <button
            type="button"
            onClick={() => setRetryCount((count) => count + 1)}
            className="mt-3 inline-flex items-center gap-2 text-sm font-medium text-red-700 hover:text-red-900"
          >
            <RefreshCw size={15} />
            Reload dashboard
          </button>
        </section>
      )}

      <section>
        <h2 className="mb-4 text-base font-semibold text-slate-800">
          Your operations
        </h2>

        <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
          {metrics.map((metric) => {
            const Icon = metric.icon

            return (
              <div
                key={metric.label}
                className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
              >
                <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-green-50 text-green-700">
                  <Icon size={21} />
                </div>

                <h3 className="mt-5 text-sm font-medium text-slate-700">
                  {metric.label}
                </h3>

                <p className="mt-2 text-2xl font-bold text-slate-900">
                  {error ? '—' : metric.value ?? '—'}
                </p>

                <p className="mt-2 text-xs text-slate-400">
                  {metric.description}
                </p>
              </div>
            )
          })}
        </div>
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="font-semibold text-slate-800">
          Recent boarding activity
        </h2>

        {error ? (
          <p className="mt-3 text-sm text-slate-500">
            Activity is unavailable until dashboard data loads.
          </p>
        ) : dashboard?.boardings.length === 0 ? (
          <p className="mt-3 text-sm text-slate-500">
            No boarding activity to display yet.
          </p>
        ) : (
          <div className="mt-4 divide-y divide-slate-100">
            {dashboard?.boardings.slice(0, 5).map((boarding) => (
              <div
                key={boarding.id}
                className="flex flex-wrap items-center justify-between gap-3 py-4"
              >
                <div>
                  <p className="text-sm font-medium text-slate-800">
                    Boarding #{boarding.id}
                  </p>

                  <p className="mt-1 text-xs text-slate-500">
                    Animal #{boarding.animal_id}
                    {' · '}
                    Farm #{boarding.farm_id}
                  </p>
                </div>

                <div className="text-right">
                  <span className="inline-flex rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700">
                    {formatStatus(boarding.status)}
                  </span>

                  <p className="mt-1 text-xs text-slate-400">
                    {formatDate(boarding.created_at)}
                  </p>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
export default DashboardPage
