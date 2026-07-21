import { create } from 'zustand'
import type { SensorEvent } from '@carebridge/shared'
import type { DemoScenario, ExecutionPlan, OfflineRecovery } from '@/features/sensor/sensor-api'

export type DashboardSensorMode = 'live' | 'demo' | 'emergency'
export type RecoveryPhase = 'online' | 'offline' | 'recovering' | 'complete'
export type NetworkMode = 'good' | 'weak' | 'offline' | 'recovery'
type ApprovalRequest = Readonly<{ planId: string; message: string }>
type LiveRecord = Record<string, unknown>

type AppStore = {
  readonly isReady: boolean
  readonly live: SensorEvent[]
  readonly sensorMode: DashboardSensorMode
  readonly simulateFailure: boolean
  readonly scenario: DemoScenario
  readonly plan: ExecutionPlan | null
  readonly toolEvents: string[]
  readonly doctor: LiveRecord | null
  readonly doctorReview: LiveRecord | null
  readonly offlineTimeline: string[]
  readonly offlineRecovery: OfflineRecovery | null
  readonly recoveryPhase: RecoveryPhase
  readonly networkMode: NetworkMode
  readonly networkTimeline: string[]
  readonly ambulance: LiveRecord | null
  readonly approval: ApprovalRequest | null
  readonly conversation: string[]
  readonly markReady: () => void
  readonly addLiveEvent: (event: SensorEvent) => void
  readonly setSensorMode: (mode: DashboardSensorMode) => void
  readonly setSimulateFailure: (enabled: boolean) => void
  readonly setScenario: (scenario: DemoScenario) => void
  readonly setPlan: (plan: ExecutionPlan | null) => void
  readonly addToolEvent: (event: string) => void
  readonly setDoctor: (doctor: LiveRecord | null) => void
  readonly setDoctorReview: (review: LiveRecord | null) => void
  readonly addOfflineTimelineEvent: (event: string) => void
  readonly setOfflineRecovery: (recovery: OfflineRecovery | null) => void
  readonly setRecoveryPhase: (phase: RecoveryPhase) => void
  readonly setNetworkMode: (mode: NetworkMode) => void
  readonly addNetworkTimelineEvent: (event: string) => void
  readonly setAmbulance: (ambulance: LiveRecord | null) => void
  readonly setApproval: (approval: ApprovalRequest | null) => void
  readonly addConversation: (message: string) => void
  /** Clears only presentation data that belongs to a completed or missing emergency session. */
  readonly clearEmergencyPresentation: () => void
}

export const useAppStore = create<AppStore>((set) => ({
  isReady: false,
  live: [],
  sensorMode: 'live',
  simulateFailure: false,
  scenario: 'healthy-pregnancy',
  plan: null,
  toolEvents: [],
  doctor: null,
  doctorReview: null,
  offlineTimeline: [],
  offlineRecovery: null,
  recoveryPhase: 'online',
  networkMode: 'good',
  networkTimeline: ['Good Network', 'Cloud processing ready'],
  ambulance: null,
  approval: null,
  conversation: [],
  markReady: () => set({ isReady: true }),
  addLiveEvent: (event) =>
    set((state) => ({
      live: [event, ...state.live.filter((item) => item.id !== event.id)].slice(0, 50),
    })),
  setSensorMode: (sensorMode) => set({ sensorMode }),
  setSimulateFailure: (simulateFailure) => set({ simulateFailure }),
  setScenario: (scenario) => set({ scenario }),
  setPlan: (plan) => set({ plan }),
  addToolEvent: (event) => set((state) => ({ toolEvents: [event, ...state.toolEvents] })),
  setDoctor: (doctor) => set({ doctor }),
  setDoctorReview: (doctorReview) => set({ doctorReview }),
  addOfflineTimelineEvent: (event) =>
    set((state) => ({ offlineTimeline: [...state.offlineTimeline, event] })),
  setOfflineRecovery: (offlineRecovery) => set({ offlineRecovery }),
  setRecoveryPhase: (recoveryPhase) => set({ recoveryPhase }),
  setNetworkMode: (networkMode) => set({ networkMode }),
  addNetworkTimelineEvent: (event) =>
    set((state) => ({ networkTimeline: [...state.networkTimeline, event] })),
  setAmbulance: (ambulance) => set({ ambulance }),
  setApproval: (approval) => set({ approval }),
  addConversation: (message) =>
    set((state) => ({ conversation: [message, ...state.conversation] })),
  clearEmergencyPresentation: () =>
    set({
      plan: null,
      approval: null,
      doctor: null,
      doctorReview: null,
      ambulance: null,
      toolEvents: [],
      conversation: [],
      offlineTimeline: [],
      offlineRecovery: null,
      recoveryPhase: 'online',
    }),
}))
