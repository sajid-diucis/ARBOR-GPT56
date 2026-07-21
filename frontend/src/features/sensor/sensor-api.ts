import type { SensorEvent } from '@carebridge/shared'
import { environment } from '@/services/environment'

export type HealthStatus = Readonly<{
  status: 'ok'
  database: 'connected'
  ai: Readonly<{
    provider: 'openai'
    connected: boolean
    latency_ms: number | null
    configuration_valid: boolean
    retry_count: number
    current_mode: 'online' | 'offline'
    internet: 'online' | 'offline' | 'unknown'
    api_reachable: boolean
    error_type: 'authentication' | 'configuration' | 'provider' | 'timeout' | null
  }>
}>

export type CloudStatus = Readonly<{
  mode: 'CLOUD' | 'OFFLINE'
  apiReachable: boolean
  latencyMs: number | null
  retryCount: number
}>

export type DemoScenario = 'healthy-pregnancy' | 'moderate-risk-pregnancy' | 'emergency-pregnancy'

export type AgentAction = 'find_doctor' | 'find_ambulance' | 'generate_report' | 'notify_husband'
export type PlanTask = Readonly<{
  action: AgentAction
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'WAITING_APPROVAL' | 'DECLINED'
  result: string | null
}>
export type ExecutionPlan = Readonly<{
  id: string
  goal: string
  owner: 'AI Agent'
  status: 'PENDING' | 'RUNNING' | 'WAITING_APPROVAL' | 'OFFLINE' | 'COMPLETED' | 'DECLINED'
  tasks: PlanTask[]
  currentTask: string | null
  alternativeStrategy: string | null
  currentConstraints: Readonly<{
    approval?: boolean | null
    maxFee?: number | null
    preferredHospital?: string | null
    avoidHospital?: string | null
    doctorGender?: 'Female' | 'Male' | null
    preferredArea?: string | null
    availability?: 'Available' | 'Any' | null
    ambulanceAllowed?: boolean | null
  }>
  executionGraph: string[]
  selectedDoctor?: string | null
  sessionId?: string | null
  sessionStatus?: 'PREVIEW' | 'ACTIVE' | 'RECOVERING' | 'COMPLETED' | 'CANCELLED'
  plannerVersion?: number
  executionVersion?: number
  latestEvidenceTimestamp?: string | null
}>

export type ClinicalAssessmentResponse = Readonly<{
  assessment: Readonly<{
    riskLevel: 'LOW' | 'MODERATE' | 'HIGH' | 'EMERGENCY'
    confidence: number
    summary: string
    reasoningSteps: string[]
    evidence: string[]
    recommendation: string
    recommendedActions: AgentAction[]
  }>
  inputContext: Record<string, unknown>
  generatedAt: string
  plan: ExecutionPlan
}>

export type CurrentSessionResponse = Readonly<{
  emergencyStatus: 'ACTIVE' | 'RECOVERING'
  assessment: ClinicalAssessmentResponse['assessment']
  plannerStatus: ExecutionPlan
  approvalStatus: 'PENDING' | 'WAITING_APPROVAL' | 'NOT_REQUIRED'
  latestTimeline: string[]
  offlineStatus: OfflineRecovery
}>

async function request<T>(path: string): Promise<T> {
  const response = await fetch(new URL(path, environment.VITE_API_BASE_URL))
  if (!response.ok) throw new Error(`Sensor request failed with status ${response.status}.`)
  return response.json() as Promise<T>
}

async function post<T>(path: string): Promise<T> {
  const response = await fetch(new URL(path, environment.VITE_API_BASE_URL), { method: 'POST' })
  if (!response.ok) throw new Error(`Agent request failed with status ${response.status}.`)
  return response.json() as Promise<T>
}

export async function fetchLatestSensorEvent(): Promise<SensorEvent> {
  return request<SensorEvent>('/sensor/latest')
}
export async function fetchSensorHistory(): Promise<SensorEvent[]> {
  return request<SensorEvent[]>('/sensor/history')
}
export async function fetchHealth(): Promise<HealthStatus> {
  return request('/health')
}
export async function fetchCloudStatus(simulateFailure: boolean): Promise<CloudStatus> {
  return request(`/cloud-status?simulate_failure=${simulateFailure}`)
}
export async function fetchClinicalAssessment(
  scenario: DemoScenario,
  simulateFailure: boolean,
): Promise<ClinicalAssessmentResponse> {
  return request(`/clinical-assessment?scenario=${scenario}&simulate_failure=${simulateFailure}`)
}
export async function fetchCurrentSession(): Promise<CurrentSessionResponse | null> {
  const response = await fetch(new URL('/api/session/current', environment.VITE_API_BASE_URL))
  if (response.status === 404) return null
  if (!response.ok) throw new Error(`Session request failed with status ${response.status}.`)
  return response.json() as Promise<CurrentSessionResponse>
}
export async function startAgentRun(planId: string): Promise<ExecutionPlan> {
  return post(`/agent-runs/${planId}`)
}
export async function setOfflineMode(enabled: boolean): Promise<OfflineRecovery> {
  return post(`/offline-mode?enabled=${enabled}`)
}

export type OfflineTimelineEvent = Readonly<{
  timestamp: string
  eventType: string
  summary: string
  status: string
}>
export type OfflineRecovery = Readonly<{
  offline: boolean
  networkState?: 'OFFLINE' | 'RECOVERING' | 'ONLINE'
  offlineDurationSeconds: number
  eventCount: number
  timeline: OfflineTimelineEvent[]
  eventsLost: number
  highestHeartRate?: number | null
  highestTemperature?: number | null
  highestEmg?: number | null
  localActions?: string[]
  recoveryAnalysis?: Readonly<{
    observations: ReadonlyArray<
      Readonly<{
        timestamp: string
        heartRate: number
        temperature: number
        movement: number
        emg: number
      }>
    >
    observedChanges: string[]
    reasoning: string
    conclusion: string
  }>
}>
