import {
  ArrowRight,
  CheckCircle2,
  HeartHandshake,
  MapPin,
  Sprout,
  Warehouse,
} from 'lucide-react'
import { Link } from 'react-router'
import { useAuth } from '../context/useAuth'

const benefits = [
  {
    icon: MapPin,
    title: 'Discover hosting farms',
    description:
      'Explore farms offering livestock accommodation and care services.',
  },
  {
    icon: HeartHandshake,
    title: 'Connect livestock owners and farms',
    description:
      'Bring livestock owners and suitable hosting facilities together.',
  },
  {
    icon: CheckCircle2,
    title: 'Manage hosting arrangements',
    description:
      'Submit boarding requests, agree on rates and follow hosting progress.',
  },
]

function LandingPage() {
  const { isAuthenticated } = useAuth()

  return (
    <div className="min-h-screen bg-[#f8faf6] text-slate-900">
      <header className="border-b border-emerald-100 bg-white">
        <nav className="mx-auto flex max-w-7xl items-center justify-between px-5 py-5 sm:px-8">
          <Link to="/" className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-800 text-white">
              <Sprout size={24} />
            </div>

            <div>
              <span className="block text-lg font-bold tracking-tight text-emerald-950">
                Partner LiveFarms
              </span>
              <span className="text-xs text-slate-500">
                Livestock Hosting Services
              </span>
            </div>
          </Link>

          <div className="flex items-center gap-3">
            {isAuthenticated ? (
              <Link
                to="/dashboard"
                className="rounded-lg bg-emerald-800 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-emerald-900"
              >
                My workspace
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="hidden rounded-lg px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-emerald-50 sm:inline-flex"
                >
                  Sign in
                </Link>

                <Link
                  to="/register"
                  className="rounded-lg bg-emerald-800 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-emerald-900"
                >
                  Get started
                </Link>
              </>
            )}
          </div>
        </nav>
      </header>

      <main>
        <section className="relative overflow-hidden bg-emerald-950">
          <div className="absolute -right-32 -top-32 h-96 w-96 rounded-full bg-emerald-800/40 blur-3xl" />

          <div className="relative mx-auto grid max-w-7xl items-center gap-12 px-5 py-20 sm:px-8 lg:grid-cols-2 lg:py-28">
            <div>
              <span className="inline-flex rounded-full border border-emerald-700 bg-emerald-900/60 px-4 py-2 text-xs font-semibold uppercase tracking-wider text-emerald-200">
                A new way to access livestock facilities
              </span>

              <h1 className="mt-7 max-w-2xl text-4xl font-bold leading-tight tracking-tight text-white sm:text-5xl lg:text-6xl">
                Your livestock deserves a good place to call home.
              </h1>

              <p className="mt-6 max-w-xl text-base leading-8 text-emerald-100 sm:text-lg">
                Connect with farms that have the space, facilities and
                people to host and care for your livestock. Turn
                available farm infrastructure into a hosting opportunity.
              </p>

              <div className="mt-9 flex flex-col gap-3 sm:flex-row">
                <Link
                  to="/register"
                  className="inline-flex items-center justify-center gap-2 rounded-lg bg-white px-6 py-3.5 text-sm font-bold text-emerald-950 transition hover:bg-emerald-50"
                >
                  Get started
                  <ArrowRight size={18} />
                </Link>

                <a
                  href="#how-it-works"
                  className="inline-flex items-center justify-center rounded-lg border border-emerald-600 px-6 py-3.5 text-sm font-semibold text-white transition hover:bg-emerald-900"
                >
                  Discover how it works
                </a>
              </div>
            </div>

            <div className="relative">
              <div className="rounded-3xl border border-emerald-700 bg-emerald-900/70 p-7 shadow-2xl sm:p-9">
                <div className="flex items-center gap-3">
                  <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-emerald-700 text-emerald-100">
                    <Warehouse size={25} />
                  </div>

                  <div>
                    <p className="font-semibold text-white">
                      Livestock hosting
                    </p>
                    <p className="text-sm text-emerald-200">
                      Connecting people, farms and livestock
                    </p>
                  </div>
                </div>

                <div className="mt-8 space-y-4">
                  <div className="rounded-xl bg-white/10 p-5">
                    <p className="text-sm font-semibold text-emerald-200">
                      For livestock owners
                    </p>
                    <p className="mt-2 text-lg font-semibold text-white">
                      Find a farm to host your animals.
                    </p>
                    <p className="mt-2 text-sm leading-6 text-emerald-100">
                      Discover facilities and request livestock boarding.
                    </p>
                  </div>

                  <div className="rounded-xl bg-white/10 p-5">
                    <p className="text-sm font-semibold text-emerald-200">
                      For farm owners
                    </p>
                    <p className="mt-2 text-lg font-semibold text-white">
                      Make your farm available for hosting.
                    </p>
                    <p className="mt-2 text-sm leading-6 text-emerald-100">
                      Offer available capacity and manage hosting
                      arrangements.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section className="mx-auto max-w-7xl px-5 py-20 sm:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <p className="text-sm font-bold uppercase tracking-wider text-emerald-700">
              One connected platform
            </p>

            <h2 className="mt-3 text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
              Making livestock hosting easier.
            </h2>

            <p className="mt-4 leading-7 text-slate-600">
              Partner LiveFarms connects livestock owners with farms
              offering hosting facilities and livestock care services.
            </p>
          </div>

          <div className="mt-12 grid gap-6 md:grid-cols-3">
            {benefits.map((benefit) => {
              const Icon = benefit.icon

              return (
                <article
                  key={benefit.title}
                  className="rounded-2xl border border-slate-200 bg-white p-7 shadow-sm transition hover:-translate-y-1 hover:shadow-md"
                >
                  <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-emerald-50 text-emerald-800">
                    <Icon size={24} />
                  </div>

                  <h3 className="mt-5 text-lg font-bold text-slate-900">
                    {benefit.title}
                  </h3>

                  <p className="mt-3 text-sm leading-7 text-slate-600">
                    {benefit.description}
                  </p>
                </article>
              )
            })}
          </div>
        </section>

        <section
          id="how-it-works"
          className="border-y border-emerald-100 bg-white py-20"
        >
          <div className="mx-auto max-w-7xl px-5 sm:px-8">
            <div className="text-center">
              <p className="text-sm font-bold uppercase tracking-wider text-emerald-700">
                How it works
              </p>

              <h2 className="mt-3 text-3xl font-bold tracking-tight">
                From farm discovery to livestock hosting.
              </h2>
            </div>

            <div className="mt-12 grid gap-8 md:grid-cols-3">
              {[
                {
                  number: '01',
                  title: 'Register',
                  description:
                    'Create an account to get started, whether you need livestock hosting, offer farm hosting, or both.',
                },
                {
                  number: '02',
                  title: 'Connect',
                  description:
                    'Find a suitable farm or make your farm available for hosting.',
                },
                {
                  number: '03',
                  title: 'Host livestock',
                  description:
                    'Agree on hosting terms, manage boarding and coordinate animal care.',
                },
              ].map((step) => (
                <div key={step.number} className="text-center">
                  <span className="text-3xl font-bold text-emerald-700">
                    {step.number}
                  </span>

                  <h3 className="mt-4 text-lg font-bold">
                    {step.title}
                  </h3>

                  <p className="mx-auto mt-3 max-w-sm text-sm leading-7 text-slate-600">
                    {step.description}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="mx-auto max-w-5xl px-5 py-20 text-center sm:px-8">
          <h2 className="text-3xl font-bold tracking-tight text-slate-900">
            Ready to make livestock hosting easier?
          </h2>

          <p className="mx-auto mt-4 max-w-xl leading-7 text-slate-600">
            Join Partner LiveFarms and connect with opportunities
            in livestock hosting.
          </p>

          {!isAuthenticated && (
            <Link
              to="/register"
              className="mt-8 inline-flex items-center gap-2 rounded-lg bg-emerald-800 px-7 py-3.5 text-sm font-semibold text-white transition hover:bg-emerald-900"
            >
              Create your account
              <ArrowRight size={18} />
            </Link>
          )}
        </section>
      </main>

      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-col gap-3 px-5 py-7 text-sm text-slate-500 sm:flex-row sm:items-center sm:justify-between sm:px-8">
          <p className="font-semibold text-emerald-900">
            Partner LiveFarms
          </p>

          <p>
            Connecting livestock owners with hosting farms.
          </p>

          <p>© {new Date().getFullYear()} Partner LiveFarms</p>
        </div>
      </footer>
    </div>
  )
}

export default LandingPage
