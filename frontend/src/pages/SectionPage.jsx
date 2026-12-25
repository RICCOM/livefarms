function SectionPage({ title, description }) {
  return (
    <section className="mx-auto max-w-7xl">
      <h1 className="text-2xl font-bold tracking-tight text-slate-900">
        {title}
      </h1>

      <p className="mt-2 text-sm text-slate-500">
        {description}
      </p>

      <div className="mt-8 rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
        <p className="font-medium text-slate-700">
          {title} module
        </p>

        <p className="mt-2 text-sm text-slate-500">
          This module will be implemented in a future development milestone.
        </p>
      </div>
    </section>
  )
}

export default SectionPage