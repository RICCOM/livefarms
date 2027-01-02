
import { useEffect, useState } from 'react'
import {
  AlertCircle,
  CheckCircle2,
  ClipboardList,
  RefreshCw,
} from 'lucide-react'

import { useAuth } from '../context/useAuth'
import { getAnimals } from '../services/animalService'
import { getDiscoverableFarms } from '../services/farmService'
import { createBoardingRequest } from '../services/boardingService'

function BoardingPage() {
  const { token, user } = useAuth()

  const [animals, setAnimals] = useState([])
  const [farms, setFarms] = useState([])
  const [refreshCount, setRefreshCount] = useState(0)
  const [isLoading, setIsLoading] = useState(true)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const [form, setForm] = useState({
    animal_id: '',
    farm_id: '',
    start_date: '',
    end_date: '',
    notes: '',
  })

  useEffect(() => {
    if (user?.role !== 'farmer' || !token) {
      return
    }

    let cancelled = false

    Promise.all([
      getAnimals(token),
      getDiscoverableFarms(token),
    ])
      .then(([animalData, farmData]) => {
        if (cancelled) return

        setAnimals(animalData)
        setFarms(farmData)
        setError('')
      })
      .catch((requestError) => {
        if (cancelled) return

        setError(
          requestError.message || 'Unable to load boarding options.',
        )
      })
      .finally(() => {
        if (!cancelled) {
          setIsLoading(false)
        }
      })

    return () => {
      cancelled = true
    }
  }, [user?.role, token, refreshCount])

  function handleRefresh() {
    setIsLoading(true)
    setError('')
    setSuccess('')
    setRefreshCount((count) => count + 1)
  }

  function handleChange(event) {
    const { name, value } = event.target

    setForm((current) => ({
      ...current,
      [name]: value,
    }))

    setError('')
    setSuccess('')
  }

  async function handleSubmit(event) {
    event.preventDefault()

    setError('')
    setSuccess('')

    if (!form.animal_id || !form.farm_id || !form.start_date) {
      setError(
        'Please select an animal, a hosting farm and a start date.',
      )
      return
    }

    if (form.end_date && form.end_date < form.start_date) {
      setError('The end date cannot be earlier than the start date.')
      return
    }

    const payload = {
      animal_id: Number(form.animal_id),
      farm_id: Number(form.farm_id),
      start_date: form.start_date,
      ...(form.end_date ? { end_date: form.end_date } : {}),
      ...(form.notes.trim() ? { notes: form.notes.trim() } : {}),
    }

    setIsSubmitting(true)

    try {
      const boarding = await createBoardingRequest(token, payload)

      setSuccess(
        `Your hosting request #${boarding.id} has been submitted successfully. The farm owner will review it and propose a hosting rate.`,
      )

      setForm({
        animal_id: '',
        farm_id: '',
        start_date: '',
        end_date: '',
        notes: '',
      })
    } catch (requestError) {
      setError(
        requestError.message || 'Unable to submit your hosting request.',
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  if (user?.role !== 'farmer') {
    return (
      <section className="mx-auto max-w-7xl">
        <h1 className="text-2xl font-bold text-slate-900">
          Boarding
        </h1>
        <p className="mt-2 text-sm text-slate-500">
          Boarding requests are available in the farmer workspace.
        </p>
      </section>
    )
  }

  return (
    <section className="mx-auto max-w-4xl">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-sm font-medium text-emerald-700">
            Livestock hosting
          </p>

          <h1 className="mt-2 text-2xl font-bold tracking-tight text-slate-900">
            Request Livestock Hosting
          </h1>

          <p className="mt-2 text-sm leading-6 text-slate-500">
            Select one of your registered animals and an available farm
            where it can be hosted and cared for.
          </p>
        </div>

        <button
          type="button"
          onClick={handleRefresh}
          disabled={isLoading}
          className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
        >
          <RefreshCw
            size={16}
            className={isLoading ? 'animate-spin' : ''}
          />
          Refresh options
        </button>
      </div>

      <div className="mt-8 rounded-xl border border-emerald-100 bg-emerald-50 p-5">
        <div className="flex items-start gap-3">
          <ClipboardList
            size={22}
            className="mt-0.5 text-emerald-700"
          />
          <div>
            <h2 className="font-semibold text-emerald-900">
              How hosting requests work
            </h2>
            <p className="mt-1 text-sm leading-6 text-emerald-800">
              Submit your request first. The farm owner will propose a
              monthly hosting rate for you to review. Farm capacity is
              reserved only after the request is approved.
            </p>
          </div>
        </div>
      </div>

      {error && (
        <div
          role="alert"
          className="mt-6 flex items-start gap-3 rounded-lg border border-red-200 bg-red-50 p-4"
        >
          <AlertCircle
            size={20}
            className="mt-0.5 shrink-0 text-red-600"
          />
          <p className="text-sm text-red-700">{error}</p>
        </div>
      )}

      {success && (
        <div
          role="status"
          className="mt-6 flex items-start gap-3 rounded-lg border border-emerald-200 bg-emerald-50 p-4"
        >
          <CheckCircle2
            size={20}
            className="mt-0.5 shrink-0 text-emerald-600"
          />
          <p className="text-sm leading-6 text-emerald-800">
            {success}
          </p>
        </div>
      )}

      {isLoading ? (
        <div className="mt-8 rounded-xl border border-slate-200 bg-white p-8 text-center">
          <p className="text-sm text-slate-500">
            Loading your livestock and available farms...
          </p>
        </div>
      ) : (
        <form
          onSubmit={handleSubmit}
          className="mt-8 space-y-6 rounded-xl border border-slate-200 bg-white p-6 shadow-sm"
        >
          {animals.length === 0 ? (
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-4">
              <h2 className="font-medium text-amber-900">
                No registered livestock found
              </h2>
              <p className="mt-1 text-sm leading-6 text-amber-800">
                Register an animal in your Livestock workspace before
                requesting hosting.
              </p>
            </div>
          ) : (
            <div>
              <label
                htmlFor="animal_id"
                className="mb-2 block text-sm font-medium text-slate-700"
              >
                Select livestock
              </label>
              <select
                id="animal_id"
                name="animal_id"
                value={form.animal_id}
                onChange={handleChange}
                required
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-3 text-sm text-slate-800 focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-100"
              >
                <option value="">Choose a registered animal</option>
                {animals.map((animal) => (
                  <option key={animal.id} value={animal.id}>
                    {[
                      animal.name || animal.tag_number,
                      animal.species,
                      animal.tag_number,
                    ]
                      .filter(Boolean)
                      .join(' · ')}
                  </option>
                ))}
              </select>
            </div>
          )}

          <div>
            <label
              htmlFor="farm_id"
              className="mb-2 block text-sm font-medium text-slate-700"
            >
              Select hosting farm
            </label>
            <select
              id="farm_id"
              name="farm_id"
              value={form.farm_id}
              onChange={handleChange}
              required
              disabled={farms.length === 0}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-3 text-sm text-slate-800 focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-100 disabled:bg-slate-100"
            >
              <option value="">Choose an available farm</option>
              {farms.map((farm) => (
                <option key={farm.id} value={farm.id}>
                  {farm.name}
                  {' — '}
                  {[farm.town, farm.county].filter(Boolean).join(', ')}
                  {' — '}
                  {farm.available_capacity} spaces available
                </option>
              ))}
            </select>
            {farms.length === 0 && (
              <p className="mt-2 text-xs text-slate-500">
                No hosting farms with available capacity were found.
              </p>
            )}
          </div>

          <div className="grid gap-5 sm:grid-cols-2">
            <div>
              <label
                htmlFor="start_date"
                className="mb-2 block text-sm font-medium text-slate-700"
              >
                Requested start date
              </label>
              <input
                id="start_date"
                name="start_date"
                type="date"
                value={form.start_date}
                onChange={handleChange}
                required
                className="w-full rounded-lg border border-slate-300 px-3 py-3 text-sm focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-100"
              />
            </div>

            <div>
              <label
                htmlFor="end_date"
                className="mb-2 block text-sm font-medium text-slate-700"
              >
                Requested end date
                <span className="ml-1 font-normal text-slate-400">
                  (optional)
                </span>
              </label>
              <input
                id="end_date"
                name="end_date"
                type="date"
                min={form.start_date || undefined}
                value={form.end_date}
                onChange={handleChange}
                className="w-full rounded-lg border border-slate-300 px-3 py-3 text-sm focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-100"
              />
            </div>
          </div>

          <div>
            <label
              htmlFor="notes"
              className="mb-2 block text-sm font-medium text-slate-700"
            >
              Additional information
              <span className="ml-1 font-normal text-slate-400">
                (optional)
              </span>
            </label>
            <textarea
              id="notes"
              name="notes"
              rows={4}
              maxLength={2000}
              value={form.notes}
              onChange={handleChange}
              placeholder="Share any relevant information about your livestock or hosting requirements."
              className="w-full resize-y rounded-lg border border-slate-300 px-3 py-3 text-sm focus:border-emerald-600 focus:outline-none focus:ring-2 focus:ring-emerald-100"
            />
          </div>

          <div className="border-t border-slate-100 pt-5">
            <button
              type="submit"
              disabled={
                isSubmitting ||
                isLoading ||
                animals.length === 0 ||
                farms.length === 0
              }
              className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-emerald-700 px-5 py-3 text-sm font-semibold text-white transition hover:bg-emerald-800 disabled:cursor-not-allowed disabled:opacity-50 sm:w-auto"
            >
              {isSubmitting
                ? 'Submitting request...'
                : 'Submit hosting request'}
            </button>
            <p className="mt-3 text-xs leading-5 text-slate-500">
              Submitting this request does not reserve farm capacity or
              confirm a hosting price.
            </p>
          </div>
        </form>
      )}
    </section>
  )
}

export default BoardingPage
