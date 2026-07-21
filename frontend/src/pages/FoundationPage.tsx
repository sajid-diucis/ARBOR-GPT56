import { type DashboardView, SensorDashboard } from '@/features/sensor/SensorDashboard'

export function FoundationPage({ view = 'mother' }: Readonly<{ view?: DashboardView }>) {
  return <SensorDashboard view={view} />
}
