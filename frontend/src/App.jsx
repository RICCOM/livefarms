
function App() {
  return (
    <main className="flex min-h-screen flex-col">
      <header className="border-b border-green-100 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-5">
          <a href="/" className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-green-700 text-xl text-white">
              P
            </div>

            <div>
              <h1 className="text-lg font-bold tracking-tight text-green-950">
                Partner LiveFarms
              </h1>
              <p className="text-xs text-gray-500">
                Livestock Infrastructure Platform
              </p>
            </div>
          </a>

          <span className="rounded-full bg-green-50 px-4 py-2 text-sm font-medium text-green-800">
            Platform development
          </span>
        </div>
      </header>

      <section className="flex flex-1 items-center justify-center px-6 py-20">
        <div className="max-w-3xl text-center">
          <span className="inline-flex rounded-full bg-green-100 px-4 py-2 text-sm font-semibold text-green-800">
            Welcome to Partner LiveFarms
          </span>

          <h2 className="mt-8 text-4xl font-bold tracking-tight text-green-950 sm:text-6xl">
            Connecting livestock owners with farm infrastructure.
          </h2>

          <p className="mx-auto mt-6 max-w-2xl text-lg leading-8 text-gray-600">
            A digital platform for managing livestock, farms, boarding
            services, animal care and agricultural investments.
          </p>

          <div className="mt-10 flex flex-wrap justify-center gap-4">
            <div className="rounded-xl border border-green-100 bg-white px-6 py-4 shadow-sm">
              <p className="text-sm font-medium text-gray-500">
                Frontend
              </p>
              <p className="mt-1 font-semibold text-green-800">
                React + Vite
              </p>
            </div>

            <div className="rounded-xl border border-green-100 bg-white px-6 py-4 shadow-sm">
              <p className="text-sm font-medium text-gray-500">
                Styling
              </p>
              <p className="mt-1 font-semibold text-green-800">
                Tailwind CSS 4
              </p>
            </div>

            <div className="rounded-xl border border-green-100 bg-white px-6 py-4 shadow-sm">
              <p className="text-sm font-medium text-gray-500">
                Backend
              </p>
              <p className="mt-1 font-semibold text-green-800">
                Flask API
              </p>
            </div>
          </div>
        </div>
      </section>

      <footer className="border-t border-green-100 bg-white px-6 py-6 text-center text-sm text-gray-500">
        © {new Date().getFullYear()} Partner LiveFarms. All rights reserved.
      </footer>
    </main>
  )
}

export default App
