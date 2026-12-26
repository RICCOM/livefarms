import { Link } from 'react-router'

function AuthPageLayout({
  title,
  description,
  children,
  footer,
}) {
  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-50 px-4 py-10">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <Link
            to="/"
            className="text-2xl font-bold tracking-tight text-emerald-700"
          >
            Partner LiveFarms
          </Link>

          <p className="mt-2 text-sm text-slate-500">
            Livestock infrastructure management
          </p>
        </div>

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
          <h1 className="text-2xl font-semibold text-slate-900">
            {title}
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            {description}
          </p>

          <div className="mt-6">
            {children}
          </div>
        </section>

        {footer && (
          <div className="mt-6 text-center text-sm text-slate-600">
            {footer}
          </div>
        )}
      </div>
    </main>
  )
}

export default AuthPageLayout