import {
  Sprout,
  Beef,
  ClipboardList,
  HeartPulse,
} from 'lucide-react'

const metrics = [
  {
    label: 'My Farms',
    icon: Sprout,
  },
  {
    label: 'Livestock',
    icon: Beef,
  },
  {
    label: 'Boarding Requests',
    icon: ClipboardList,
  },
  {
    label: 'Animal Care',
    icon: HeartPulse,
  },
]

function DashboardPage() {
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
          Manage your farms, livestock, boarding services and
          animal care from one workspace.
        </p>
      </section>

      <section>
        <h2 className="mb-4 text-base font-semibold text-slate-800">
          Your operations
        </h2>

        <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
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

                <p className="mt-2 text-xs text-slate-400">
                  Data will appear when connected to the API.
                </p>
              </div>
            )
          })}
        </div>
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="font-semibold text-slate-800">
          Recent activity
        </h2>

        <p className="mt-3 text-sm text-slate-500">
          No activity to display yet.
        </p>
      </section>
    </div>
  )
}

export default DashboardPage