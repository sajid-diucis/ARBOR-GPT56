import { Link, NavLink, Outlet } from 'react-router-dom'
import { useAppStore } from '@/store/app-store'

const navigation = [
  { to: '/mother', label: 'Mother', shortLabel: 'M' },
  { to: '/doctor', label: 'Doctor', shortLabel: 'D' },
  { to: '/caregiver', label: 'Caregiver', shortLabel: 'C' },
  { to: '/judge', label: 'Judge View', shortLabel: 'J' },
]

export function AppLayout() {
  const { sensorMode, networkMode, recoveryPhase, plan } = useAppStore()
  const emergencyActive = sensorMode === 'emergency' || plan?.status === 'RUNNING'
  const networkLabel =
    recoveryPhase === 'recovering'
      ? 'Recovery'
      : recoveryPhase === 'offline' || networkMode === 'offline'
        ? 'Offline Protection'
        : networkMode === 'weak'
          ? 'Weak Network'
          : 'Good Network'

  return (
    <main className="min-h-screen bg-slate-50 text-slate-900">
      <nav
        aria-label="Stakeholder views"
        className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/95 px-4 py-3 shadow-sm backdrop-blur"
      >
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-3">
          <Link
            to="/"
            className="mr-auto flex items-center gap-3 rounded-xl focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900"
          >
            <span className="grid size-9 place-items-center rounded-xl bg-slate-900 text-sm font-black text-white">
              A
            </span>
            <div>
              <span className="block text-sm font-black tracking-tight text-slate-950">ARBOR</span>
              <span className="block text-[11px] font-medium text-slate-500">
                Maternal emergency demo
              </span>
            </div>
          </Link>
          <div className="flex flex-wrap items-center gap-1.5 rounded-xl bg-slate-100 p-1">
            {navigation.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end
                className={({ isActive }) =>
                  `inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-semibold transition focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900 ${
                    isActive
                      ? 'bg-white text-slate-950 shadow-sm'
                      : 'text-slate-600 hover:bg-white/70 hover:text-slate-950'
                  }`
                }
              >
                <span className="grid size-5 place-items-center rounded-md bg-slate-200/80 text-[10px] font-black text-slate-700">
                  {item.shortLabel}
                </span>
                {item.label}
              </NavLink>
            ))}
          </div>
          <div className="hidden items-center gap-2 text-xs font-bold lg:flex">
            <span
              className={`rounded-full px-2.5 py-1 ${emergencyActive ? 'bg-rose-100 text-rose-800' : 'bg-emerald-50 text-emerald-800'}`}
            >
              {emergencyActive ? 'Emergency Active' : 'Monitoring'}
            </span>
            <span className="rounded-full bg-slate-100 px-2.5 py-1 text-slate-700">
              {networkLabel}
            </span>
          </div>
        </div>
      </nav>
      <Outlet />
    </main>
  )
}
