import { Link } from 'react-router-dom'

const workspaces = [
  {
    to: '/mother',
    eyebrow: 'Health Monitoring',
    title: 'Mother',
    description: 'A calm, focused view of maternal wellbeing, live sensors, and safety guidance.',
    mark: 'M',
    classes: 'border-rose-200 bg-rose-50 hover:border-rose-300 hover:bg-rose-100/70',
    markClasses: 'bg-rose-600 text-white',
  },
  {
    to: '/caregiver',
    eyebrow: 'AI Requests',
    title: 'Caregiver',
    description: 'Clear approvals and messages for family members supporting the active case.',
    mark: 'C',
    classes: 'border-violet-200 bg-violet-50 hover:border-violet-300 hover:bg-violet-100/70',
    markClasses: 'bg-violet-600 text-white',
  },
  {
    to: '/doctor',
    eyebrow: 'Clinical Review',
    title: 'Doctor',
    description: 'A concise case review workspace for clinical assessment and next decisions.',
    mark: 'D',
    classes: 'border-indigo-200 bg-indigo-50 hover:border-indigo-300 hover:bg-indigo-100/70',
    markClasses: 'bg-indigo-600 text-white',
  },
  {
    to: '/judge',
    eyebrow: 'AI Coordination',
    title: 'Judge',
    description: 'A read-only view of reasoning, planning, tool execution, and continuity.',
    mark: 'J',
    classes: 'border-sky-200 bg-sky-50 hover:border-sky-300 hover:bg-sky-100/70',
    markClasses: 'bg-sky-600 text-white',
  },
] as const

export function LandingPage() {
  return (
    <section className="mx-auto max-w-7xl px-4 py-10 sm:px-6 sm:py-16">
      <div className="relative overflow-hidden rounded-3xl bg-slate-950 px-6 py-10 text-white shadow-2xl shadow-slate-900/20 sm:px-10 sm:py-14">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_right,_rgba(56,189,248,0.25),_transparent_38%),radial-gradient(circle_at_bottom_left,_rgba(129,140,248,0.22),_transparent_40%)]" />
        <div className="relative max-w-3xl">
          <p className="text-xs font-black uppercase tracking-[0.2em] text-sky-300">
            OpenAI GPT-5.6 Hackathon
          </p>
          <h1 className="mt-4 text-5xl font-black tracking-tight sm:text-6xl">ARBOR</h1>
          <p className="mt-4 text-xl font-semibold text-slate-100 sm:text-2xl">
            AI-powered Maternal Emergency Response Platform
          </p>
          <p className="mt-5 max-w-2xl text-base leading-7 text-slate-300">
            Explore one live emergency through the right workspace for each participant. Every view
            shares the same real-time case state.
          </p>
        </div>
      </div>

      <div className="mt-10 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-black uppercase tracking-[0.16em] text-slate-500">
            Demo workspaces
          </p>
          <h2 className="mt-1 text-3xl font-black tracking-tight text-slate-950">
            Choose a perspective
          </h2>
        </div>
        <p className="max-w-sm text-sm leading-6 text-slate-600">
          This is a demonstration role selector, not authentication. Switching workspaces keeps the
          same live workflow in context.
        </p>
      </div>

      <div className="mt-6 grid gap-4 md:grid-cols-2">
        {workspaces.map((workspace) => (
          <Link
            key={workspace.to}
            to={workspace.to}
            className={`group rounded-2xl border p-6 shadow-sm transition focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-slate-900 ${workspace.classes}`}
          >
            <div className="flex items-start justify-between gap-4">
              <span
                className={`grid size-12 place-items-center rounded-2xl text-base font-black shadow-sm ${workspace.markClasses}`}
              >
                {workspace.mark}
              </span>
              <span className="text-sm font-bold text-slate-500 transition group-hover:translate-x-0.5">
                Open workspace →
              </span>
            </div>
            <p className="mt-7 text-xs font-black uppercase tracking-[0.16em] text-slate-500">
              {workspace.eyebrow}
            </p>
            <h3 className="mt-1 text-2xl font-black tracking-tight text-slate-950">
              {workspace.title}
            </h3>
            <p className="mt-3 max-w-md text-sm leading-6 text-slate-700">
              {workspace.description}
            </p>
          </Link>
        ))}
      </div>
    </section>
  )
}
