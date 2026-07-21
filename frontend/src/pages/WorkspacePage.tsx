import { Navigate, useParams } from 'react-router-dom'
import { type DashboardView } from '@/features/sensor/SensorDashboard'
import { FoundationPage } from './FoundationPage'

const workspaceViews: Readonly<Record<string, DashboardView>> = {
  mother: 'mother',
  caregiver: 'husband',
  doctor: 'doctor',
  judge: 'judge',
  ambulance: 'ambulance',
  husband: 'husband',
}

export function WorkspacePage() {
  const { workspace } = useParams()
  const view = workspace ? workspaceViews[workspace] : undefined

  if (!view) return <Navigate to="/" replace />
  return <FoundationPage view={view} />
}
