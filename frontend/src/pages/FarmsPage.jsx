import { useCallback, useEffect, useRef, useState } from 'react'
import {
  AlertCircle,
  Building2,
  MapPin,
  RefreshCw,
  Sprout,
} from 'lucide-react'

import { useAuth } from '../context/useAuth'
import { getDiscoverableFarms } from '../services/farmService'

function formatRate(rate, currency) {
  if (rate === null || rate === undefined) {
    return 'Rate not yet set'
  }

  const amount = Number(rate)

  if (!Number.isFinite(amount)) {
    return 'Rate unavailable'
  }

  return `${currency || 'KES'} ${amount.toLocaleString('en-KE')}/month`
}

function getFacilities(facilities) {
  if (Array.isArray(facilities)) {
    return facilities.filter(
      (facility) => typeof facility === 'string' && facility.trim(),
    )
  }

  if (typeof facilities === 'string' && facilities.trim()) {
    return [facilities]
  }

  return []
}

function FarmCard({ farm }) {
  const facilities = getFacilities(farm.facilities)

  return (
    <article className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition hover:shadow-md">
      <div className="flex items-start justify-between gap-4">
        <div className="flex min-w-0 items-center gap-3">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700">
            <Building2 size={22} />
          </div>

          <div className="min-w-0">
            <h2 className="truncate text-lg font-semibold text-slate-900">
              {farm.name}
            </h2>

            <p className="mt-1 flex items-center gap-1 text-sm text-slate-500">
              <MapPin size={14} />
              {[farm.town, farm.county].filter(Boolean).join(', ') || 'Location unavailable'}
            </p>
          </div>
        </div>

        <span className="shrink-0 rounded-full bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700">
          Available
        </span>
      </div>

      {farm.description && (
        <p className="mt-4 text-sm leading-6 text-slate-600">
          {farm.description}
        </p>
      )}

      <div className="mt-5 grid grid-cols-2 gap-3">
        <div className="rounded-lg bg-slate-50 p-3">
          <p className="text-xs text-slate-500">Available spaces</p>
          <p className="mt-1 text-lg font-semibold text-slate-900">
            {farm.available_capacity}
          </p>
        </div>

        <div className="rounded-lg bg-slate-50 p-3">
          <p className="text-xs text-slate-500">Total capacity</p>
          <p className="mt-1 text-lg font-semibold text-slate-900">
            {farm.capacity}
          </p>
        </div>
      </div>

      <div className="mt-4">
        <p className="text-xs text-slate-500">Monthly hosting rate</p>
        <p className="mt-1 font-semibold text-emerald-700">
          {formatRate(farm.monthly_rate, farm.currency)}
        </p>
      </div>

      {facilities.length > 0 && (
        <div className="mt-4 border-t border-slate-100 pt-4">
          <p className="mb-2 text-xs font-medium text-slate-500">
            Available facilities
          </p>

          <div className="flex flex-wrap gap-2">
            {facilities.map((facility, index) => (
              <span
                key={`${farm.id}-${facility}-${index}`}
                className="rounded-full bg-slate-100 px-3 py-1 text-xs text-slate-600"
              >
                {facility}
              </span>
            ))}
          </div>
        </div>
      )}
    </article>
  )
}

function FarmsPage() {
  const { token, user } = useAuth()

  const [farms, setFarms] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState('')

  const requestId = useRef(0)

  const loadFarms = useCallback(async () => {
    const currentRequest = ++requestId.current

    setIsLoading(true)
    setError('')

    try {
      const data = await getDiscoverableFarms(token)

      if (currentRequest === requestId.current) {
        setFarms(data)
      }
    } catch (requestError) {
      if (currentRequest === requestId.current) {
        setError(
          requestError.message || 'Unable to load hosting farms.',
        )
      }
    } finally {
      if (currentRequest === requestId.current) {
        setIsLoading(false)
      }
    }
  }, [token])

  useEffect(() => {
    if (user?.role !== 'farmer') {
      return undefined
    }

    let cancelled = false
    const currentRequest = ++requestId.current

    getDiscoverableFarms(token)
      .then((data) => {
        if (!cancelled && currentRequest === requestId.current) {
          setFarms(data)
          setError('')
        }
      })
      .catch((requestError) => {
        if (!cancelled && currentRequest === requestId.current) {
          setError(
            requestError.message || 'Unable to load hosting farms.',
          )
        }
      })
      .finally(() => {
        if (!cancelled && currentRequest === requestId.current) {
          setIsLoading(false)
        }
      })

    return () => {
      cancelled = true
      requestId.current += 1
    }
  }, [token, user?.role])

  if (user?.role !== 'farmer') {
    return (
      <section className="mx-auto max-w-7xl">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Farms
        </h1>
        <p className="mt-2 text-sm text-slate-500">
          This workspace will be implemented in a later farm-management milestone.
        </p>
      </section>
    )
  }

  return (
    <section className="mx-auto max-w-7xl">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Find Hosting Farms
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            Discover farms with available space to host and care for your livestock.
          </p>
        </div>

        <button
          type="button"
          onClick={loadFarms}
          disabled={isLoading}
          className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <RefreshCw size={16} className={isLoading ? 'animate-spin' : ''} />
          Refresh
        </button>
      </div>

      <div className="mt-8 rounded-xl border border-emerald-100 bg-emerald-50 p-5">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-white text-emerald-700">
            <Sprout size={21} />
          </div>

          <div>
            <p className="text-sm text-emerald-800">
              Available hosting farms
            </p>

            <p className="text-2xl font-bold text-emerald-900">
              {isLoading ? '—' : farms.length}
            </p>
          </div>
        </div>
      </div>

      {isLoading && (
        <div className="mt-8 grid gap-5 md:grid-cols-2 xl:grid-cols-3">
          {[1, 2, 3].map((item) => (
            <div
              key={item}
              className="h-64 animate-pulse rounded-xl bg-slate-200"
            />
          ))}
        </div>
      )}

      {!isLoading && error && (
        <div className="mt-8 rounded-xl border border-red-200 bg-red-50 p-5">
          <div className="flex items-start gap-3">
            <AlertCircle className="mt-0.5 text-red-600" size={20} />

            <div>
              <p className="font-medium text-red-800">
                Unable to load hosting farms
              </p>

              <p className="mt-1 text-sm text-red-700">
                {error}
              </p>

              <button
                type="button"
                onClick={loadFarms}
                className="mt-3 text-sm font-semibold text-red-800 underline"
              >
                Try again
              </button>
            </div>
          </div>
        </div>
      )}

      {!isLoading && !error && farms.length === 0 && (
        <div className="mt-8 rounded-xl border border-dashed border-slate-300 bg-white px-6 py-14 text-center">
          <Sprout className="mx-auto text-slate-400" size={32} />

          <h2 className="mt-4 font-semibold text-slate-800">
            No hosting farms available
          </h2>

          <p className="mt-2 text-sm text-slate-500">
            There are currently no active farms with available hosting capacity.
            Please check again later.
          </p>
        </div>
      )}

      {!isLoading && !error && farms.length > 0 && (
        <div className="mt-8 grid gap-5 md:grid-cols-2 xl:grid-cols-3">
          {farms.map((farm) => (
            <FarmCard key={farm.id} farm={farm} />
          ))}
        </div>
      )}
    </section>
  )
}

export default FarmsPage
