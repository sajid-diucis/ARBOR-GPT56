import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import type { SensorEvent } from '@carebridge/shared'
import {
  type ExecutionPlan,
  fetchCurrentSession,
  type OfflineRecovery,
  fetchClinicalAssessment,
  fetchCloudStatus,
  fetchHealth,
  fetchLatestSensorEvent,
  fetchSensorHistory,
  startAgentRun,
  setOfflineMode,
} from './sensor-api'
import { useSensorStream } from './use-sensor-stream'
import { environment } from '@/services/environment'
import { type NetworkMode, useAppStore } from '@/store/app-store'

const time = (value: string) => new Date(value).toLocaleTimeString()

export type DashboardView = 'mother' | 'doctor' | 'husband' | 'ambulance' | 'judge'

const viewDetails: Readonly<
  Record<
    DashboardView,
    Readonly<{
      title: string
      description: string
      demoLabel: string
      accent: string
      icon: string
    }>
  >
> = {
  mother: {
    title: 'Mother View',
    description: 'Live wellbeing and AI-supported care status for the Demo Patient.',
    demoLabel: 'Demo Patient',
    accent: 'text-rose-700',
    icon: '♥',
  },
  doctor: {
    title: 'Doctor View',
    description: 'Incoming case review and clinical response workspace.',
    demoLabel: 'Demo Doctor Registry',
    accent: 'text-indigo-700',
    icon: '✚',
  },
  husband: {
    title: 'Caregiver View',
    description: 'Family collaboration with the active care plan.',
    demoLabel: 'Demo Family Portal',
    accent: 'text-violet-700',
    icon: '◌',
  },
  ambulance: {
    title: 'Ambulance View',
    description: 'Emergency transport status from the Demo Ambulance Network.',
    demoLabel: 'Demo Ambulance Network',
    accent: 'text-orange-700',
    icon: '↗',
  },
  judge: {
    title: 'Judge View',
    description: 'Read-only view of the live AI agent workflow.',
    demoLabel: 'Hackathon Demonstration',
    accent: 'text-sky-700',
    icon: '◈',
  },
}

export function SensorDashboard({ view = 'mother' }: Readonly<{ view?: DashboardView }>) {
  const {
    live,
    sensorMode,
    simulateFailure,
    scenario,
    plan,
    toolEvents,
    doctor,
    doctorReview,
    offlineTimeline,
    offlineRecovery,
    recoveryPhase,
    networkMode,
    networkTimeline,
    ambulance,
    approval,
    conversation,
    addLiveEvent,
    setSensorMode,
    setSimulateFailure,
    setScenario,
    setPlan,
    addToolEvent,
    setDoctor,
    setDoctorReview,
    addOfflineTimelineEvent,
    setOfflineRecovery,
    setRecoveryPhase,
    setNetworkMode,
    addNetworkTimelineEvent,
    setAmbulance,
    setApproval,
    addConversation,
    clearEmergencyPresentation,
  } = useAppStore()
  const [caregiverMessage, setCaregiverMessage] = useState('')
  const [doctorNotes, setDoctorNotes] = useState('')
  const [reportPreviewOpen, setReportPreviewOpen] = useState(false)
  const caregiverSocket = useRef<WebSocket | null>(null)
  const demoEscalationTimer = useRef<number | null>(null)
  const emergencyStartPlan = useRef<string | null>(null)
  const recoveryTimer = useRef<number | null>(null)
  const hydratedSessionSnapshot = useRef<string | null>(null)
  const history = useQuery({ queryKey: ['sensor', 'history'], queryFn: fetchSensorHistory })
  const latestQuery = useQuery({
    queryKey: ['sensor', 'latest'],
    queryFn: fetchLatestSensorEvent,
    retry: 1,
  })
  const health = useQuery({ queryKey: ['health'], queryFn: fetchHealth, refetchInterval: 15000 })
  const currentSession = useQuery({
    queryKey: ['session', 'current'],
    queryFn: fetchCurrentSession,
    retry: false,
  })
  const cloudStatus = useQuery({
    queryKey: ['cloud-status', simulateFailure],
    queryFn: () => fetchCloudStatus(simulateFailure),
    refetchInterval: 15000,
  })
  const onEvent = useCallback((event: SensorEvent) => addLiveEvent(event), [addLiveEvent])
  const socket = useSensorStream(onEvent)
  const events = useMemo(
    () =>
      Array.from(
        new Map([...live, ...(history.data ?? [])].map((item) => [item.id, item])).values(),
      ).sort((a, b) => Date.parse(b.timestamp) - Date.parse(a.timestamp)),
    [live, history.data],
  )
  const latest = live[0] ?? latestQuery.data
  const assessment = useQuery({
    queryKey: ['clinical-assessment', scenario, latest?.id, simulateFailure],
    queryFn: () => fetchClinicalAssessment(scenario, simulateFailure),
    enabled: Boolean(latest),
  })
  useEffect(() => {
    const snapshot = currentSession.data
    if (snapshot === null) {
      hydratedSessionSnapshot.current = null
      clearEmergencyPresentation()
      return
    }
    if (!snapshot?.plannerStatus || !snapshot.offlineStatus) return
    const snapshotKey = [
      snapshot.plannerStatus.id,
      snapshot.plannerStatus.plannerVersion,
      snapshot.plannerStatus.executionVersion,
      snapshot.plannerStatus.status,
      snapshot.plannerStatus.currentTask,
      snapshot.approvalStatus,
      snapshot.emergencyStatus,
      snapshot.offlineStatus.networkState,
      snapshot.offlineStatus.eventCount,
    ].join('|')
    if (hydratedSessionSnapshot.current === snapshotKey) return
    hydratedSessionSnapshot.current = snapshotKey
    const snapshotPlan = snapshot.plannerStatus
    setPlan(snapshotPlan)
    setOfflineRecovery(snapshot.offlineStatus)
    if (snapshot.offlineStatus.networkState === 'OFFLINE') {
      setNetworkMode('offline')
      setRecoveryPhase('offline')
    } else if (snapshot.emergencyStatus === 'RECOVERING') {
      setNetworkMode('recovery')
      setRecoveryPhase('recovering')
    }
    if (snapshot.approvalStatus === 'WAITING_APPROVAL') {
      const doctorOffer = snapshotPlan.tasks.find((task) => task.action === 'find_doctor')?.result
      setApproval({
        planId: snapshotPlan.id,
        message: doctorOffer
          ? `Patient needs a doctor. ${doctorOffer} Would you like me to continue with this doctor?`
          : 'Caregiver approval is required to continue the active emergency plan.',
      })
    }
  }, [
    currentSession.data,
    clearEmergencyPresentation,
    setApproval,
    setOfflineRecovery,
    setPlan,
    setNetworkMode,
    setRecoveryPhase,
  ])
  useEffect(() => {
    const sessionPlan = assessment.data?.plan
    if (sensorMode !== 'emergency' || !sessionPlan?.sessionId) return
    if (
      !plan ||
      sessionPlan.id !== plan.id ||
      (sessionPlan.plannerVersion ?? 0) > (plan.plannerVersion ?? 0)
    ) {
      setPlan(sessionPlan)
    }
  }, [assessment.data?.plan, plan, sensorMode, setPlan])
  useEffect(() => {
    const websocket = new WebSocket(new URL('/ws/caregiver', environment.VITE_WS_BASE_URL))
    caregiverSocket.current = websocket
    websocket.onmessage = (message) => {
      try {
        const event = JSON.parse(message.data) as {
          type?: string
          payload?: Record<string, unknown>
        }
        if (!event.type || !event.payload) return
        const payload = event.payload
        if (event.type === 'plan_updated') setPlan(payload as unknown as ExecutionPlan)
        if (event.type === 'tool_updated') {
          const action = String(payload.action ?? 'tool')
          const outcome = payload.success === true ? 'Success' : 'Failed'
          addToolEvent(`${outcome} · ${action}: ${String(payload.summary ?? '')}`)
        }
        if (event.type === 'conversation_message') {
          addConversation(`AI: ${String(payload.message ?? '')}`)
        }
        if (event.type === 'caregiver_message') {
          addConversation(`Caregiver: ${String(payload.message ?? '')}`)
        }
        if (event.type === 'agent_understanding') {
          addConversation(`AI Understanding: ${String(payload.message ?? '')}`)
        }
        if (event.type === 'doctor_updated') setDoctor(payload)
        if (event.type === 'doctor_review_requested') {
          setDoctorReview(payload)
          setReportPreviewOpen(false)
        }
        if (event.type === 'doctor_response') setDoctorReview(null)
        if (event.type === 'offline_event') {
          const summary = String(payload.summary ?? 'Local continuity event')
          addOfflineTimelineEvent(summary)
          if (summary === 'Cloud unavailable') setRecoveryPhase('offline')
          if (summary === 'Reconnected') setRecoveryPhase('recovering')
          if (summary === 'Voice guidance started' && 'speechSynthesis' in window) {
            window.speechSynthesis.speak(
              new SpeechSynthesisUtterance(
                'Emergency protection remains active while cloud services reconnect.',
              ),
            )
          }
        }
        if (event.type === 'offline_recovery') {
          setOfflineRecovery(payload as unknown as OfflineRecovery)
          setNetworkMode('good')
          addNetworkTimelineEvent('Synchronization complete')
          addNetworkTimelineEvent('Cloud restored')
          setRecoveryPhase('recovering')
          if (recoveryTimer.current) window.clearTimeout(recoveryTimer.current)
          recoveryTimer.current = window.setTimeout(() => setRecoveryPhase('complete'), 3500)
        }
        if (event.type === 'network_state') {
          const state = payload.state
          if (state === 'OFFLINE') {
            setNetworkMode('offline')
            setRecoveryPhase('offline')
          }
          if (state === 'RECOVERING') setRecoveryPhase('recovering')
          if (state === 'ONLINE') setNetworkMode('good')
        }
        if (event.type === 'ambulance_updated') setAmbulance(payload)
        if (event.type === 'approval_requested') {
          const planId = payload.planId
          const message = payload.message
          if (typeof planId === 'string' && typeof message === 'string')
            setApproval({ planId, message })
        }
        if (event.type === 'constraints_updated') setApproval(null)
      } catch {
        console.warn('Ignored an invalid caregiver WebSocket event.')
      }
    }
    return () => {
      websocket.close()
      if (recoveryTimer.current) window.clearTimeout(recoveryTimer.current)
    }
  }, [
    addConversation,
    addOfflineTimelineEvent,
    addToolEvent,
    addNetworkTimelineEvent,
    setAmbulance,
    setApproval,
    setDoctor,
    setDoctorReview,
    setOfflineRecovery,
    setNetworkMode,
    setRecoveryPhase,
    setPlan,
  ])
  const sendCaregiverMessage = (message: string) => {
    const planId = approval?.planId ?? activePlan?.id
    if (!planId || !message.trim() || caregiverSocket.current?.readyState !== WebSocket.OPEN) return
    caregiverSocket.current.send(
      JSON.stringify({ type: 'caregiver_message', planId, message: message.trim() }),
    )
    setCaregiverMessage('')
  }
  const sendDoctorResponse = (
    response: 'ACCEPT_CASE' | 'NEED_MORE_INFORMATION' | 'REJECT_CASE',
  ) => {
    const planId = doctorReview?.planId
    if (typeof planId !== 'string' || caregiverSocket.current?.readyState !== WebSocket.OPEN) return
    caregiverSocket.current.send(
      JSON.stringify({ type: 'doctor_response', planId, response, notes: doctorNotes.trim() }),
    )
    setDoctorNotes('')
  }
  const activePlan = plan ?? currentSession.data?.plannerStatus ?? assessment.data?.plan ?? null
  const isOffline =
    recoveryPhase === 'offline' ||
    simulateFailure ||
    activePlan?.status === 'OFFLINE' ||
    offlineRecovery?.offline === true
  const activeAssessment = assessment.data?.assessment ?? currentSession.data?.assessment
  const riskLevel = activeAssessment?.riskLevel ?? 'MONITORING'
  const doctorOffer = useMemo(() => {
    const result = activePlan?.tasks.find((task) => task.action === 'find_doctor')?.result
    if (!activePlan?.selectedDoctor || !result) return null
    const fee = result.match(/BDT\s+(\d+)/i)?.[1]
    const availability = result.match(/Next availability:\s*([^.]+)/i)?.[1]
    return {
      name: activePlan.selectedDoctor,
      fee: fee ? `BDT ${fee}` : 'Fee confirmed',
      availability: availability ?? 'Availability confirmed',
      detail: result,
      gender: activePlan.currentConstraints.doctorGender ?? 'Any gender',
    }
  }, [activePlan])
  const highestHeartRate = Math.max(...live.map((event) => event.heartRate), 0)
  const highestTemperature = Math.max(...live.map((event) => event.temperature), 0)
  const demoObservation =
    scenario === 'emergency-pregnancy'
      ? {
          timeline: '04:45',
          speech: 'Weak / unresponsive',
          battery: '78%',
          summary: 'Movement remains extremely low. Emergency protection is active.',
        }
      : scenario === 'moderate-risk-pregnancy'
        ? {
            timeline: '03:10',
            speech: 'Slightly slower',
            battery: '82%',
            summary: 'Fever and limited movement require close observation.',
          }
        : {
            timeline: '02:30',
            speech: 'Normal',
            battery: '96%',
            summary: 'Early warning signs are being monitored in the deterministic demo.',
          }
  const networkDetails =
    networkMode === 'recovery'
      ? {
          badge: 'Recovery',
          latency: 'Paused',
          retry: 'Complete',
          cloud: 'Synchronizing',
          decision: 'Review Offline Evidence',
          reason: 'Normal online coordination remains paused until the continuity review finishes.',
          mode: 'Recovery Review',
        }
      : networkMode === 'weak'
        ? {
            badge: 'Weak Network',
            latency: '2200 ms',
            retry: '2 / 3',
            cloud: 'Degraded',
            decision: 'Retry Cloud',
            reason: 'Latency high but acceptable; cloud responded after retry.',
            mode: 'Weak Cloud',
          }
        : networkMode === 'offline'
          ? {
              badge: 'Offline Protection',
              latency: 'Unavailable',
              retry: '3 / 3',
              cloud: 'Unavailable',
              decision: 'Switch to Local Protection',
              reason: 'Cloud unavailable after maximum retries.',
              mode: 'Offline Protection',
            }
          : {
              badge: 'Good Network',
              latency: '<200 ms',
              retry: '0',
              cloud: 'Healthy',
              decision: 'Use Cloud',
              reason: 'Healthy latency and cloud availability.',
              mode: 'Cloud',
            }
  const networkBadge =
    recoveryPhase === 'recovering' || networkMode === 'recovery'
      ? 'Recovery'
      : isOffline
        ? 'Offline Protection'
        : networkDetails.badge
  const details = viewDetails[view]
  const showMother = view === 'mother'
  const showDoctor = view === 'doctor'
  const showCaregiver = view === 'husband'
  const showAmbulance = view === 'ambulance'
  const showJudge = view === 'judge'
  const showJudgeOperational = showJudge && recoveryPhase !== 'recovering'
  const updateNetworkMode = (nextMode: NetworkMode) => {
    if (nextMode === 'recovery') {
      if (!isOffline) return
      setNetworkMode('recovery')
      setRecoveryPhase('recovering')
      addNetworkTimelineEvent('Recovery review started')
      void setOfflineMode(false)
      return
    }
    setNetworkMode(nextMode)
    if (nextMode === 'good') {
      setSimulateFailure(false)
      addNetworkTimelineEvent(
        isOffline ? 'Recovery required before returning online' : 'Cloud restored',
      )
      return
    }
    if (nextMode === 'weak') {
      setSimulateFailure(false)
      addNetworkTimelineEvent('Latency increased')
      addNetworkTimelineEvent('Retry #1')
      addNetworkTimelineEvent('Retry #2')
      addNetworkTimelineEvent('Cloud recovered after retry')
      return
    }
    setSimulateFailure(true)
    setRecoveryPhase('offline')
    addNetworkTimelineEvent('Weak Network')
    addNetworkTimelineEvent('Retry failed')
    addNetworkTimelineEvent('Offline Protection Activated')
    void setOfflineMode(true)
  }
  useEffect(() => {
    if (demoEscalationTimer.current) window.clearTimeout(demoEscalationTimer.current)
    if (sensorMode === 'live') {
      setScenario('healthy-pregnancy')
      return
    }
    if (sensorMode === 'emergency') {
      setPlan(null)
      setOfflineRecovery(null)
      setRecoveryPhase('online')
      setScenario('emergency-pregnancy')
      return
    }
    setScenario('healthy-pregnancy')
    demoEscalationTimer.current = window.setTimeout(() => {
      setScenario('moderate-risk-pregnancy')
      demoEscalationTimer.current = window.setTimeout(() => setSensorMode('emergency'), 6000)
    }, 10000)
    return () => {
      if (demoEscalationTimer.current) window.clearTimeout(demoEscalationTimer.current)
    }
  }, [sensorMode, setOfflineRecovery, setPlan, setRecoveryPhase, setScenario, setSensorMode])
  useEffect(() => {
    const generatedPlan = assessment.data?.plan
    if (sensorMode !== 'emergency' || !generatedPlan || generatedPlan.status !== 'PENDING') return
    if (emergencyStartPlan.current === generatedPlan.id) return
    emergencyStartPlan.current = generatedPlan.id
    void startAgentRun(generatedPlan.id).then(setPlan).catch(console.warn)
  }, [assessment.data?.plan, sensorMode, setPlan])
  const downloadReportPreview = () => {
    if (!doctorReview) return
    const report = [
      `Patient: ${String(doctorReview.patient ?? 'Demo Patient')}`,
      `Risk: ${String(doctorReview.riskLevel ?? 'Unavailable')}`,
      `AI Summary: ${String(doctorReview.summary ?? 'Unavailable')}`,
      `Recommendation: ${String(doctorReview.recommendation ?? 'Unavailable')}`,
      `Reasoning: ${activeAssessment?.reasoningSteps.join(' | ') ?? 'Unavailable'}`,
    ].join('\n')
    const url = URL.createObjectURL(new Blob([report], { type: 'text/plain' }))
    const link = document.createElement('a')
    link.href = url
    link.download = 'carebridge-clinical-report.txt'
    link.click()
    URL.revokeObjectURL(url)
  }
  return (
    <section className="mx-auto grid max-w-7xl gap-5 px-4 py-6 sm:px-6 lg:grid-cols-12 lg:py-8">
      <header className="dashboard-card relative overflow-hidden p-6 lg:col-span-12 lg:p-7">
        <div className="absolute inset-x-0 top-0 h-1 bg-gradient-to-r from-sky-500 via-indigo-500 to-violet-500" />
        <div className="flex flex-wrap items-start justify-between gap-5">
          <div className="max-w-2xl">
            <p
              className={`inline-flex items-center gap-2 text-xs font-black uppercase tracking-[0.16em] ${details.accent}`}
            >
              <span className="grid size-6 place-items-center rounded-lg bg-current/10 text-[10px]">
                {details.icon}
              </span>
              {details.demoLabel}
            </p>
            <h1 className="mt-3 text-3xl font-black tracking-tight text-slate-950 sm:text-4xl">
              {details.title}
            </h1>
            <p className="mt-2 text-base leading-7 text-slate-600">{details.description}</p>
          </div>
          <span
            className={`inline-flex items-center gap-2 rounded-full px-4 py-2 text-sm font-bold ring-1 ring-inset ${
              networkBadge === 'Good Network'
                ? 'bg-emerald-50 text-emerald-800 ring-emerald-200'
                : networkBadge === 'Weak Network'
                  ? 'bg-amber-50 text-amber-900 ring-amber-200'
                  : networkBadge === 'Recovery'
                    ? 'bg-sky-50 text-sky-900 ring-sky-200'
                    : 'bg-slate-100 text-slate-800 ring-slate-200'
            }`}
          >
            <span className="size-2 rounded-full bg-current" aria-hidden="true" />
            {networkBadge}
          </span>
        </div>
        {showJudge && offlineRecovery && recoveryPhase === 'complete' && (
          <p className="mt-4 rounded-xl bg-emerald-50 px-4 py-3 text-sm font-bold text-emerald-900">
            Synchronization Complete · {offlineRecovery.eventsLost} Events Lost · Timeline Updated
          </p>
        )}
      </header>
      {recoveryPhase === 'offline' && (
        <section className="rounded-2xl border border-slate-600 bg-slate-900 px-6 py-5 text-white shadow-lg shadow-slate-900/10 lg:col-span-12">
          <p className="text-sm font-bold uppercase tracking-[0.16em] text-slate-200">
            Offline Protection Active
          </p>
          <p className="mt-2 text-lg font-semibold">Patient is protected locally.</p>
          <p className="mt-1 text-sm text-slate-200">
            Cloud unavailable · Planner paused · Local monitoring, voice guidance, and event caching
            remain active.
          </p>
        </section>
      )}
      {recoveryPhase === 'recovering' && (
        <section className="rounded-2xl border border-sky-200 bg-sky-50 px-6 py-5 text-sky-950 shadow-sm lg:col-span-12">
          <p className="text-sm font-bold uppercase tracking-[0.16em] text-blue-700">
            Recovery in Progress
          </p>
          <p className="mt-2 text-lg font-semibold">
            Uploading offline events and restoring continuity of care.
          </p>
          <p className="mt-1 text-sm">
            Generating continuity summary · Synchronizing doctor timeline · Resuming cloud
            coordination
          </p>
        </section>
      )}
      {showMother && (
        <article className="dashboard-card overflow-hidden p-5 sm:p-7 lg:col-span-8">
          <div
            className={`relative overflow-hidden rounded-2xl p-6 sm:p-8 ${
              riskLevel === 'EMERGENCY'
                ? 'bg-rose-700 text-white'
                : riskLevel === 'MODERATE' || riskLevel === 'HIGH'
                  ? 'bg-amber-100 text-amber-950'
                  : 'bg-emerald-100 text-emerald-950'
            }`}
          >
            <p className="text-xs font-black uppercase tracking-[0.16em]">
              Current Emergency State
            </p>
            <div className="mt-3 flex flex-wrap items-end justify-between gap-4">
              <h2 className="text-4xl font-black tracking-tight sm:text-5xl">{riskLevel}</h2>
              <span className="rounded-full bg-white/85 px-3 py-1.5 text-sm font-black text-slate-900 shadow-sm">
                Risk: {riskLevel}
              </span>
            </div>
            <p className="mt-4 max-w-xl text-base font-medium leading-6">
              {isOffline ? 'Offline Protection Active' : 'Network monitoring active'}
            </p>
          </div>
          <div className="mt-7 flex flex-wrap items-end justify-between gap-3">
            <div>
              <p className="text-xs font-black uppercase tracking-[0.16em] text-slate-500">
                Mother Monitoring
              </p>
              <h2 className="mt-1 text-2xl font-black tracking-tight text-slate-950">
                Live Sensor Monitor
              </h2>
            </div>
            <span className="rounded-full bg-slate-100 px-3 py-1.5 text-xs font-bold text-slate-700">
              Last update {latest ? time(latest.timestamp) : 'pending'}
            </span>
          </div>
          <label className="mt-5 block text-sm font-bold text-slate-700" htmlFor="sensor-mode">
            Sensor Mode
          </label>
          <select
            id="sensor-mode"
            className="mt-2 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm font-medium text-slate-800 shadow-sm"
            value={sensorMode}
            onChange={(event) => setSensorMode(event.target.value as typeof sensorMode)}
          >
            <option value="live">Live Sensor</option>
            <option value="demo">Demo Sensor</option>
            <option value="emergency">Emergency</option>
          </select>
          <p className="mt-4 rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm font-medium leading-6 text-slate-700">
            {sensorMode === 'live' &&
              (socket === 'connected' && latest
                ? 'Live sensor stream connected.'
                : 'Sensor Disconnected')}
            {sensorMode === 'demo' && 'Demo sensor is monitoring a gradual maternal change.'}
            {sensorMode === 'emergency' &&
              'Emergency workflow is active across every stakeholder view.'}
          </p>
          {latest ? (
            <dl className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-3">
              <div className="metric-tile">
                <dt className="metric-label">Heart Rate</dt>
                <dd className="metric-value">{latest.heartRate} bpm</dd>
              </div>
              <div className="metric-tile">
                <dt className="metric-label">Temperature</dt>
                <dd className="metric-value">{latest.temperature} °C</dd>
              </div>
              <div className="metric-tile">
                <dt className="metric-label">Motion</dt>
                <dd className="metric-value">{latest.motion}</dd>
              </div>
              <div className="metric-tile">
                <dt className="metric-label">EMG Score</dt>
                <dd className="metric-value">{latest.emgScore}</dd>
              </div>
              <div className="metric-tile">
                <dt className="metric-label">Sensor Link</dt>
                <dd className="metric-value capitalize">{socket}</dd>
              </div>
              <div className="metric-tile">
                <dt className="metric-label">Speech Quality</dt>
                <dd className="metric-value text-base">{demoObservation.speech}</dd>
              </div>
              <div className="metric-tile">
                <dt className="metric-label">Battery</dt>
                <dd className="metric-value">{demoObservation.battery}</dd>
              </div>
            </dl>
          ) : (
            <p className="mt-3 text-sm">Waiting for the first sensor event.</p>
          )}
          <div className="mt-5 grid gap-3 border-t border-slate-200 pt-5 text-sm sm:grid-cols-2">
            <p className="dashboard-card-muted px-4 py-3 leading-6">
              <strong className="block text-xs uppercase tracking-wide text-slate-500">
                Network Status
              </strong>
              {health.isSuccess && socket === 'connected' ? 'Connected' : 'Attention required'}
            </p>
            <p className="dashboard-card-muted px-4 py-3 leading-6">
              <strong className="block text-xs uppercase tracking-wide text-slate-500">
                Protection Status
              </strong>
              {isOffline ? 'Offline Protection Active' : 'Online monitoring active'}
            </p>
          </div>
          <section className="mt-3 rounded-2xl border border-sky-100 bg-sky-50 p-4 text-sm leading-6 text-sky-950">
            <p className="text-xs font-black uppercase tracking-[0.15em] text-sky-700">
              Current Safety Instructions
            </p>
            <p className="mt-1 font-semibold">
              {riskLevel === 'EMERGENCY'
                ? 'Stay with the mother, keep monitoring active, and follow care-team guidance.'
                : 'Continue normal monitoring. The system will notify care partners if attention is needed.'}
            </p>
            <p className="mt-2 text-sky-800">
              Voice Guidance:{' '}
              {isOffline ? 'Active for local protection' : 'Ready if an emergency is detected'}
            </p>
          </section>
          {sensorMode !== 'live' && (
            <section className="mt-3 rounded-2xl border border-slate-200 bg-slate-50 p-4 text-sm leading-6 text-slate-700">
              <p className="text-xs font-black uppercase tracking-[0.15em] text-slate-500">
                Deterministic Demo Timeline · {demoObservation.timeline}
              </p>
              <p className="mt-1 font-semibold">{demoObservation.summary}</p>
              <p className="mt-1">
                Sleep: Poor · Evidence is retained during any offline interval.
              </p>
            </section>
          )}
        </article>
      )}
      {showJudgeOperational && (
        <article className="dashboard-card p-5 sm:p-6 lg:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
            <div>
              <p className="text-xs font-black uppercase tracking-[0.16em] text-violet-600">
                Explainability
              </p>
              <h2 className="mt-1 text-2xl font-black tracking-tight text-slate-950">
                AI Reasoning
              </h2>
            </div>
          </div>
          {assessment.isLoading && (
            <p className="mt-4 rounded-xl bg-sky-50 px-4 py-3 text-sm font-medium text-sky-900">
              Generating assessment…
            </p>
          )}
          {assessment.isError && (
            <p className="mt-4 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm leading-6 text-amber-900">
              Assessment unavailable while cloud access is offline or the response is invalid.
            </p>
          )}
          {activeAssessment && (
            <div className="mt-5 space-y-4 text-sm">
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-slate-50 p-4">
                <div>
                  <span className="font-medium">Risk Level: </span>
                  <span className="rounded-full bg-rose-100 px-2.5 py-1 text-xs font-black text-rose-800">
                    {activeAssessment.riskLevel}
                  </span>
                </div>
                <span className="rounded-full bg-white px-3 py-1.5 font-bold text-slate-800 shadow-sm">
                  Confidence {activeAssessment.confidence}%
                </span>
              </div>
              <details open>
                <summary className="cursor-pointer rounded-lg px-2 py-1 font-black text-slate-900 hover:bg-slate-50">
                  Reasoning steps
                </summary>
                <ul className="timeline-rail mt-3 space-y-3 leading-6 text-slate-700">
                  {activeAssessment.reasoningSteps.map((step) => (
                    <li key={step}>✓ {step}</li>
                  ))}
                </ul>
              </details>
              <div>
                <h3 className="font-black text-slate-900">Evidence used</h3>
                <ul className="mt-2 grid gap-2 sm:grid-cols-2">
                  {activeAssessment.evidence.map((item) => (
                    <li key={item}>✓ {item}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}
        </article>
      )}
      {showMother && (
        <article className="dashboard-card h-fit p-5 lg:col-span-4">
          <p className="text-xs font-black uppercase tracking-[0.16em] text-slate-500">
            Connectivity
          </p>
          <h2 className="mt-1 text-2xl font-black tracking-tight text-slate-950">Network Status</h2>
          <dl className="mt-5 space-y-1 text-sm">
            <div className="flex items-center justify-between rounded-lg px-3 py-2 hover:bg-slate-50">
              <dt>Network</dt>
              <dd>{networkDetails.badge}</dd>
            </div>
            <div className="flex items-center justify-between rounded-lg px-3 py-2 hover:bg-slate-50">
              <dt>Latency</dt>
              <dd>{networkDetails.latency}</dd>
            </div>
            <div className="flex items-center justify-between rounded-lg px-3 py-2 hover:bg-slate-50">
              <dt>Cloud</dt>
              <dd>{networkDetails.cloud}</dd>
            </div>
            <div className="flex items-center justify-between rounded-lg px-3 py-2 hover:bg-slate-50">
              <dt>Retry</dt>
              <dd>{networkDetails.retry}</dd>
            </div>
            <div className="flex items-center justify-between rounded-lg px-3 py-2 hover:bg-slate-50">
              <dt>Decision</dt>
              <dd>{networkDetails.decision}</dd>
            </div>
          </dl>
          <p className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm leading-6 text-slate-700">
            {networkDetails.reason}
          </p>
        </article>
      )}
      {showJudgeOperational && offlineTimeline.length >= 0 && (
        <article className="dashboard-card p-5 sm:p-6 lg:col-span-7">
          <p className="text-xs font-black uppercase tracking-[0.16em] text-slate-500">
            Live signal history
          </p>
          <h2 className="mt-1 text-2xl font-black tracking-tight text-slate-950">Event Timeline</h2>
          <div className="mt-5 max-h-96 space-y-2 overflow-y-auto pr-1">
            {events.map((event) => (
              <div
                key={event.id}
                className="animate-event-in rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm leading-6"
              >
                <strong>{time(event.timestamp)} · Received</strong>
                <br />
                HR {event.heartRate} · Temp {event.temperature} °C · Motion {event.motion} · EMG{' '}
                {event.emgScore}
              </div>
            ))}
            {!events.length && <p className="text-sm">No events received yet.</p>}
          </div>
        </article>
      )}
      {showJudgeOperational && offlineTimeline.length >= 0 && (
        <article className="dashboard-card p-5 sm:p-6 lg:col-span-5">
          <p className="text-xs font-black uppercase tracking-[0.16em] text-sky-600">
            Cloud safety
          </p>
          <h2 className="mt-1 text-2xl font-black tracking-tight text-slate-950">
            Cloud Decision Manager
          </h2>
          <dl className="mt-5 space-y-1 text-sm">
            <div className="flex items-center justify-between rounded-lg px-3 py-2 hover:bg-slate-50">
              <dt>Cloud Mode</dt>
              <dd
                className={`rounded px-2 py-0.5 text-xs font-semibold ${
                  cloudStatus.data?.mode === 'CLOUD'
                    ? 'bg-emerald-100 text-emerald-800'
                    : 'bg-amber-100 text-amber-800'
                }`}
              >
                {cloudStatus.data?.mode ?? 'OFFLINE'}
              </dd>
            </div>
            <div className="flex items-center justify-between rounded-lg px-3 py-2 hover:bg-slate-50">
              <dt>API Status</dt>
              <dd>{cloudStatus.data?.apiReachable ? 'Reachable' : 'Unavailable'}</dd>
            </div>
            <div className="flex items-center justify-between rounded-lg px-3 py-2 hover:bg-slate-50">
              <dt>Latency</dt>
              <dd>
                {cloudStatus.data?.latencyMs === null || cloudStatus.data?.latencyMs === undefined
                  ? 'Unavailable'
                  : `${cloudStatus.data?.latencyMs ?? 'Unavailable'} ms`}
              </dd>
            </div>
            <div className="flex items-center justify-between rounded-lg px-3 py-2 hover:bg-slate-50">
              <dt>Retry Count</dt>
              <dd>{cloudStatus.data?.retryCount ?? 0}</dd>
            </div>
          </dl>
        </article>
      )}
      {showJudge && (
        <article className="rounded-2xl border border-sky-200 bg-sky-50 p-5 shadow-sm lg:col-span-5 sm:p-6">
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-sky-700">
            Network Intelligence
          </p>
          <h2 className="mt-1 text-2xl font-black tracking-tight text-sky-950">
            Adaptive Cloud Decision
          </h2>
          <label
            className="mt-5 block text-xs font-black uppercase tracking-[0.15em] text-sky-800"
            htmlFor="judge-network-mode"
          >
            Demo Network Mode
          </label>
          <select
            id="judge-network-mode"
            className="mt-2 w-full rounded-xl border border-sky-200 bg-white px-3 py-2.5 text-sm font-bold text-sky-950 shadow-sm"
            value={networkMode}
            onChange={(event) => updateNetworkMode(event.target.value as NetworkMode)}
          >
            <option value="good">Good Network</option>
            <option value="weak">Weak Network</option>
            <option value="offline">Offline</option>
            <option value="recovery">Recovery</option>
          </select>
          <dl className="mt-5 grid grid-cols-2 gap-3 text-sm text-sky-950">
            <div className="rounded-xl bg-white/70 p-3">
              <dt>Current Network</dt>
              <dd>{networkDetails.badge}</dd>
            </div>
            <div className="rounded-xl bg-white/70 p-3">
              <dt>Latency</dt>
              <dd>{networkDetails.latency}</dd>
            </div>
            <div className="rounded-xl bg-white/70 p-3">
              <dt>Retry Count</dt>
              <dd>{networkDetails.retry}</dd>
            </div>
            <div className="rounded-xl bg-white/70 p-3">
              <dt>Cloud Health</dt>
              <dd>{networkDetails.cloud}</dd>
            </div>
            <div className="col-span-2 rounded-xl bg-white/70 p-3">
              <dt>Current Mode</dt>
              <dd>{networkDetails.mode}</dd>
            </div>
          </dl>
          <div className="mt-5 border-t border-sky-200 pt-4 text-sm leading-6">
            <p>
              <strong>Decision:</strong> {networkDetails.decision}
            </p>
            <p className="mt-1">
              <strong>Reason:</strong> {networkDetails.reason}
            </p>
          </div>
          <div className="mt-5 border-t border-sky-200 pt-4 text-sm">
            <strong className="text-sky-950">Network Timeline</strong>
            <div className="timeline-rail mt-3 space-y-3">
              {networkTimeline.slice(-6).map((item, index) => (
                <p key={`${item}-${index}`} className="leading-5 text-sky-900">
                  {item}
                </p>
              ))}
            </div>
          </div>
        </article>
      )}
      {showJudge && recoveryPhase === 'recovering' && (
        <article className="rounded-2xl border border-emerald-200 bg-emerald-50 p-5 shadow-sm lg:col-span-7 sm:p-6">
          <p className="text-xs font-black uppercase tracking-[0.16em] text-emerald-700">
            Clinical Review Workflow
          </p>
          <h2 className="mt-1 text-2xl font-black tracking-tight text-emerald-950">
            Offline Recovery Analysis
          </h2>
          <div className="timeline-rail mt-5 space-y-3 text-sm leading-6 text-emerald-950">
            <p>Offline Timeline Loaded</p>
            <p>Evidence Analysis</p>
            <p>Clinical Reasoning</p>
            <p>Summary Generated</p>
            <p>Doctor Report Generated</p>
            <p>Recovery Complete</p>
          </div>
          {offlineRecovery?.recoveryAnalysis && (
            <div className="mt-5 rounded-xl border border-emerald-200 bg-white/70 p-4 text-sm leading-6">
              <p className="font-black">Reasoning</p>
              <p className="mt-1">{offlineRecovery.recoveryAnalysis.reasoning}</p>
              <p className="mt-3 font-black">Conclusion</p>
              <p className="mt-1">{offlineRecovery.recoveryAnalysis.conclusion}</p>
            </div>
          )}
        </article>
      )}
      {showJudgeOperational && (
        <article className="dashboard-card p-5 sm:p-6 lg:col-span-5">
          <p className="text-xs font-black uppercase tracking-[0.16em] text-slate-500">
            Active emergency session
          </p>
          <h2 className="mt-1 text-2xl font-black tracking-tight text-slate-950">
            Session Debug
          </h2>
          {activePlan?.sessionId ? (
            <dl className="mt-5 space-y-3 text-sm leading-6 text-slate-700">
              <div>
                <dt className="font-black text-slate-950">Session ID</dt>
                <dd>{activePlan.sessionId}</dd>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <dt className="font-black text-slate-950">Planner Version</dt>
                  <dd>v{activePlan.plannerVersion ?? 1}</dd>
                </div>
                <div>
                  <dt className="font-black text-slate-950">Execution Version</dt>
                  <dd>v{activePlan.executionVersion ?? 1}</dd>
                </div>
              </div>
              <div>
                <dt className="font-black text-slate-950">Session Status</dt>
                <dd>{activePlan.sessionStatus ?? 'ACTIVE'}</dd>
              </div>
              <div>
                <dt className="font-black text-slate-950">Current Tool Queue</dt>
                <dd>{activePlan.tasks.map((task) => `${task.action} (${task.status})`).join(' · ')}</dd>
              </div>
              <div>
                <dt className="font-black text-slate-950">Latest Evidence</dt>
                <dd>{activePlan.latestEvidenceTimestamp ? time(activePlan.latestEvidenceTimestamp) : 'Waiting'}</dd>
              </div>
            </dl>
          ) : (
            <p className="mt-4 text-sm text-slate-600">No active emergency session.</p>
          )}
        </article>
      )}
      {showJudgeOperational && (
        <article className="dashboard-card p-5 sm:p-6 lg:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
            <div>
              <p className="text-xs font-black uppercase tracking-[0.16em] text-indigo-600">
                Agent plan
              </p>
              <h2 className="mt-1 text-2xl font-black tracking-tight text-slate-950">Planner</h2>
            </div>
          </div>
          {activePlan ? (
            <div className="mt-5 space-y-3 text-sm leading-6">
              <p>
                <strong>Goal:</strong> {activePlan.goal}
              </p>
              <p>
                <strong>Owner:</strong> {activePlan.owner} · <strong>Status:</strong>{' '}
                {activePlan.status}
              </p>
              <div className="space-y-2">
                {activePlan.tasks.map((task) => (
                  <p
                    key={task.action}
                    className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5"
                  >
                    <strong>{task.status}</strong> · {task.action}
                    {task.result ? ` — ${task.result}` : ''}
                  </p>
                ))}
              </div>
              {activePlan.alternativeStrategy && (
                <p>
                  <strong>Alternative:</strong> {activePlan.alternativeStrategy}
                </p>
              )}
              <div>
                <strong>Current Constraints:</strong>{' '}
                {Object.entries(activePlan.currentConstraints ?? {})
                  .filter(([, value]) => value !== null && value !== undefined)
                  .map(([key, value]) => `${key}: ${String(value)}`)
                  .join(' · ') || 'None'}
              </div>
            </div>
          ) : (
            <p className="mt-3 text-sm">Waiting for an AI-generated plan.</p>
          )}
        </article>
      )}
      {showJudgeOperational && (
        <article className="dashboard-card p-5 lg:col-span-5 sm:p-6">
          <p className="text-xs font-black uppercase tracking-[0.16em] text-amber-600">
            Live actions
          </p>
          <h2 className="mt-1 text-2xl font-black tracking-tight text-slate-950">Tool Timeline</h2>
          <div className="timeline-rail mt-5 space-y-3 text-sm leading-6 text-slate-700">
            {toolEvents.map((item, index) => (
              <p key={`${item}-${index}`}>{item}</p>
            ))}
            {!toolEvents.length && <p>Waiting for tool execution.</p>}
          </div>
        </article>
      )}
      {showJudgeOperational && (
        <article className="dashboard-card p-5 sm:p-6 lg:col-span-12">
          <p className="text-xs font-black uppercase tracking-[0.16em] text-violet-600">
            Human-in-the-loop trace
          </p>
          <h2 className="mt-1 text-2xl font-black tracking-tight text-slate-950">
            Human Input → AI Understanding → Plan → Tool Result → Reply
          </h2>
          <div className="timeline-rail mt-5 space-y-3 text-sm leading-6 text-slate-700">
            {conversation.slice(0, 8).map((message, index) => (
              <p key={`${message}-${index}`}>{message}</p>
            ))}
            {!conversation.length && <p>Waiting for a stakeholder interaction.</p>}
          </div>
        </article>
      )}
      {showJudgeOperational && (
        <article className="dashboard-card p-5 sm:p-6 lg:col-span-12">
          <div className="flex flex-wrap items-end justify-between gap-3 border-b border-slate-100 pb-4">
            <div>
              <p className="text-xs font-black uppercase tracking-[0.16em] text-fuchsia-600">
                Agent adaptation
              </p>
              <h2 className="mt-1 text-2xl font-black tracking-tight text-slate-950">
                Execution Graph & Replanning
              </h2>
            </div>
            <span className="rounded-full bg-slate-100 px-3 py-1.5 text-xs font-bold text-slate-700">
              Current step: {activePlan?.currentTask ?? 'Waiting'}
            </span>
          </div>
          <div className="mt-5 grid gap-3 rounded-2xl bg-slate-50 p-4 text-sm md:grid-cols-3">
            <p>
              <strong>Planner:</strong> {activePlan?.status ?? 'Waiting'}
            </p>
            <p>
              <strong>Current Tool:</strong> {activePlan?.currentTask ?? 'None'}
            </p>
            <p>
              <strong>Active Stakeholder:</strong>{' '}
              {approval
                ? 'Caregiver'
                : doctorReview
                  ? 'Doctor'
                  : ambulance
                    ? 'Ambulance'
                    : 'AI Agent'}
            </p>
            <p className="md:col-span-3">
              <strong>Human Constraints:</strong>{' '}
              {Object.entries(activePlan?.currentConstraints ?? {})
                .filter(([, value]) => value !== null && value !== undefined)
                .map(([key, value]) => `${key}: ${String(value)}`)
                .join(' · ') || 'None'}
            </p>
          </div>
          <div className="timeline-rail mt-5 space-y-3 text-sm leading-6 text-slate-700">
            {activePlan?.executionGraph?.map((item, index) => (
              <p key={`${item}-${index}`}>{item}</p>
            ))}
            {!activePlan?.executionGraph?.length && <p>Waiting for plan execution.</p>}
            {offlineTimeline.map((item, index) => (
              <p key={`offline-${item}-${index}`}>{item}</p>
            ))}
            {offlineRecovery && !offlineRecovery.offline && (
              <div className="rounded-md bg-emerald-50 p-3 text-emerald-900">
                <strong>Synchronization Timeline</strong>
                {offlineRecovery.timeline.map((item) => (
                  <p key={`${item.timestamp}-${item.summary}`}>
                    {time(item.timestamp)} · {item.summary}
                  </p>
                ))}
              </div>
            )}
          </div>
        </article>
      )}
      {showJudge && recoveryPhase === 'complete' && offlineRecovery && (
        <article className="rounded-2xl border border-emerald-200 bg-emerald-50 p-5 shadow-sm lg:col-span-12 sm:p-6">
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-emerald-700">
            Recovered Offline Session
          </p>
          <h2 className="mt-1 text-2xl font-bold text-emerald-950">Offline Recovery Analysis</h2>
          <div className="mt-4 grid gap-4 text-sm md:grid-cols-3">
            <p>
              <strong>Offline Duration</strong>
              <br />
              {offlineRecovery.offlineDurationSeconds} seconds
            </p>
            <p>
              <strong>Events Captured</strong>
              <br />
              {offlineRecovery.eventCount}
            </p>
            <p>
              <strong>Zero Events Lost</strong>
              <br />
              {offlineRecovery.eventsLost === 0
                ? 'Confirmed'
                : `${offlineRecovery.eventsLost} events lost`}
            </p>
            <p>
              <strong>Highest Heart Rate</strong>
              <br />
              {offlineRecovery.highestHeartRate ?? (highestHeartRate || 'Unavailable')} bpm
            </p>
            <p>
              <strong>Highest Temperature</strong>
              <br />
              {offlineRecovery.highestTemperature ?? (highestTemperature || 'Unavailable')} °C
            </p>
            <p>
              <strong>Emergency Trigger</strong>
              <br />
              High EMG + reduced movement
            </p>
          </div>
          <div className="mt-4 grid gap-3 border-t border-emerald-200 pt-4 text-sm md:grid-cols-2">
            <p>
              <strong>Local Actions</strong>
              <br />✓{' '}
              {(
                offlineRecovery.localActions ?? [
                  'Alarm activated',
                  'Voice guidance played',
                  'Sensor monitoring continued',
                ]
              ).join(' · ✓ ')}
            </p>
            <p>
              <strong>Cloud Recovery</strong>
              <br />✓ Timeline synchronized · ✓ Doctor notified · ✓ No events lost
            </p>
          </div>
          {offlineRecovery.recoveryAnalysis && (
            <div className="mt-5 grid gap-4 border-t border-emerald-200 pt-5 text-sm leading-6 md:grid-cols-2">
              <div>
                <h3 className="font-black text-emerald-950">Observed Changes</h3>
                <ul className="mt-2 space-y-2">
                  {offlineRecovery.recoveryAnalysis.observedChanges.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </div>
              <div>
                <h3 className="font-black text-emerald-950">Clinical Reasoning</h3>
                <p className="mt-2">{offlineRecovery.recoveryAnalysis.reasoning}</p>
                <h3 className="mt-3 font-black text-emerald-950">Conclusion</h3>
                <p className="mt-2">{offlineRecovery.recoveryAnalysis.conclusion}</p>
              </div>
            </div>
          )}
        </article>
      )}
      {showDoctor && (
        <article className="dashboard-card p-5 sm:p-7 lg:col-span-12">
          <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-5">
            <div>
              <p className="text-xs font-black uppercase tracking-[0.16em] text-indigo-600">
                Demo Doctor Registry
              </p>
              <h2 className="mt-1 text-3xl font-black tracking-tight text-slate-950">
                Doctor Dashboard
              </h2>
              <p className="mt-2 text-sm text-slate-600">
                Clinical case review and response workspace
              </p>
            </div>
            <span className="rounded-full bg-indigo-50 px-3 py-1.5 text-xs font-bold text-indigo-800">
              Incoming case
            </span>
          </div>
          <section className="mt-6 rounded-2xl border border-slate-200 bg-slate-50 p-5 text-sm leading-6">
            <h3 className="text-lg font-black text-slate-950">Patient Context</h3>
            <p className="mt-2">
              <strong>Current Condition:</strong>{' '}
              {latest
                ? `HR ${latest.heartRate} bpm · Temperature ${latest.temperature} °C · Motion ${latest.motion} · EMG ${latest.emgScore}`
                : 'Waiting for live sensor data.'}
            </p>
            <p className="mt-2">
              <strong>Risk:</strong> {assessment.data?.assessment.riskLevel ?? 'Pending'} ·{' '}
              <strong>Confidence:</strong> {activeAssessment?.confidence ?? 'Pending'}
              {activeAssessment ? '%' : ''}
            </p>
            <p className="mt-2">
              <strong>AI Clinical Summary:</strong>{' '}
              {activeAssessment?.summary ?? 'Assessment is being prepared.'}
            </p>
            <p className="mt-2">
              <strong>AI Recommendation:</strong>{' '}
              {activeAssessment?.recommendation ?? 'Awaiting assessment.'}
            </p>
            <div className="mt-4 border-t border-slate-200 pt-4">
              <strong>Evidence Summary</strong>
              <ul className="mt-2 grid gap-2 sm:grid-cols-2">
                {(activeAssessment?.evidence ?? ['Assessment is being prepared.']).map(
                  (item) => (
                    <li key={item} className="rounded-lg bg-white px-3 py-2 text-slate-700">
                      {item}
                    </li>
                  ),
                )}
              </ul>
            </div>
            <div className="mt-4 border-t border-slate-200 pt-4">
              <strong>Emergency Timeline</strong>
              <div className="timeline-rail mt-3 space-y-2 text-slate-700">
                {events.slice(0, 3).map((event) => (
                  <p key={event.id}>
                    {time(event.timestamp)} — HR {event.heartRate} bpm, EMG {event.emgScore}
                  </p>
                ))}
                {!events.length && <p>Waiting for live sensor data.</p>}
              </div>
            </div>
          </section>
          {doctorReview && (
            <div className="mt-5 grid gap-5 text-sm lg:grid-cols-[1.3fr_0.7fr]">
              <div className="space-y-3">
                <p>
                  <strong>Patient:</strong> {String(doctorReview.patient)}
                </p>
                <p>
                  <strong>Risk:</strong> {String(doctorReview.riskLevel)}
                </p>
                <p>
                  <strong>AI Summary:</strong> {String(doctorReview.summary)}
                </p>
                <p>
                  <strong>Recommendation:</strong> {String(doctorReview.recommendation)}
                </p>
                <p>
                  <strong>Timeline:</strong> Review requested in the Execution Graph.
                </p>
                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <strong>Report Preview</strong>
                    <span className="text-xs text-slate-500">Generated for this live case</span>
                  </div>
                  <p className="mt-2">
                    <strong>Reasoning:</strong>{' '}
                    {assessment.data?.assessment.reasoningSteps.join(' · ') ??
                      'Available in the AI assessment.'}
                  </p>
                  {reportPreviewOpen && (
                    <div className="mt-2 space-y-1 border-t border-slate-200 pt-2">
                      <p>
                        <strong>Patient:</strong> {String(doctorReview.patient)}
                      </p>
                      <p>
                        <strong>Risk:</strong> {String(doctorReview.riskLevel)}
                      </p>
                      <p>
                        <strong>Recommendation:</strong> {String(doctorReview.recommendation)}
                      </p>
                      <p>
                        <strong>Generated Time:</strong> {new Date().toLocaleTimeString()}
                      </p>
                    </div>
                  )}
                  <button
                    className="mt-4 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-bold text-slate-800 shadow-sm hover:bg-slate-50"
                    onClick={() => setReportPreviewOpen((open) => !open)}
                  >
                    {reportPreviewOpen ? 'Close Full Report' : 'Open Full Report'}
                  </button>
                  <button
                    className="ml-2 mt-4 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-bold text-slate-800 shadow-sm hover:bg-slate-50"
                    onClick={downloadReportPreview}
                  >
                    Download Report
                  </button>
                </div>
              </div>
              <div className="rounded-2xl border border-indigo-100 bg-indigo-50 p-4">
                <p className="text-xs font-black uppercase tracking-[0.15em] text-indigo-700">
                  Doctor Decision
                </p>
                <p className="mt-2 text-sm leading-6 text-indigo-950">
                  Choose the next clinical action. Your decision is sent to the active plan
                  immediately.
                </p>
                <label
                  className="mt-4 block text-sm font-bold text-indigo-950"
                  htmlFor="doctor-feedback"
                >
                  Optional instructions for the caregiver
                </label>
                <textarea
                  id="doctor-feedback"
                  className="mt-2 min-h-20 w-full rounded-xl border border-indigo-200 bg-white p-3 text-sm leading-6 text-slate-800"
                  value={doctorNotes}
                  onChange={(event) => setDoctorNotes(event.target.value)}
                  placeholder="Example: Bring previous prescriptions and blood pressure history."
                />
                <div className="mt-4 flex flex-wrap gap-2">
                  <button
                    className="rounded-xl bg-emerald-700 px-3 py-2 text-sm font-bold text-white shadow-sm hover:bg-emerald-800"
                    onClick={() => sendDoctorResponse('ACCEPT_CASE')}
                  >
                    Accept Case
                  </button>
                  <button
                    className="rounded-xl bg-amber-700 px-3 py-2 text-sm font-bold text-white shadow-sm hover:bg-amber-800"
                    onClick={() => sendDoctorResponse('NEED_MORE_INFORMATION')}
                  >
                    Need More Information
                  </button>
                  <button
                    className="rounded-xl bg-rose-700 px-3 py-2 text-sm font-bold text-white shadow-sm hover:bg-rose-800"
                    onClick={() => sendDoctorResponse('REJECT_CASE')}
                  >
                    Reject Case
                  </button>
                </div>
              </div>
            </div>
          )}
          {doctor ? (
            <dl className="mt-3 space-y-1 text-sm">
              <div>Doctor: {String(doctor.doctorName)}</div>
              <div>Specialty: {String(doctor.specialty)}</div>
              <div>Hospital: {String(doctor.hospital)}</div>
              <div>
                {doctor.unavailableDoctor
                  ? `${String(doctor.unavailableDoctor)} unavailable; alternative selected.`
                  : 'Available doctor selected.'}
              </div>
            </dl>
          ) : !doctorReview ? (
            <p className="mt-3 text-sm">Waiting for doctor search.</p>
          ) : null}
          {recoveryPhase === 'complete' && offlineRecovery && (
            <div className="mt-5 rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-950">
              <p className="font-bold uppercase tracking-wide text-emerald-700">
                Offline Continuity Report
              </p>
              <h3 className="mt-1 text-lg font-semibold">Observed offline clinical history</h3>
              <p>Offline Duration: {offlineRecovery.offlineDurationSeconds} seconds</p>
              <p>Number of Events: {offlineRecovery.eventCount}</p>
              <p>
                Highest Heart Rate:{' '}
                {offlineRecovery.highestHeartRate ?? (highestHeartRate || 'Unavailable')} bpm
              </p>
              <p>
                Highest Temperature:{' '}
                {offlineRecovery.highestTemperature ?? (highestTemperature || 'Unavailable')} °C
              </p>
              <p>
                Offline continuity report attached · Recovery timestamp:{' '}
                {new Date().toLocaleTimeString()}
              </p>
              <p>Emergency Progression: High EMG + reduced movement</p>
              <p>Local Actions: Alarm activated · Voice guidance · Sensor monitoring</p>
              <p>Synchronization complete · {offlineRecovery.eventsLost} Events Lost</p>
              <div className="mt-2 space-y-1">
                {offlineRecovery.timeline.map((item) => (
                  <p key={`${item.timestamp}-${item.summary}`}>
                    {time(item.timestamp)} {item.summary}
                  </p>
                ))}
              </div>
              {offlineRecovery.recoveryAnalysis && (
                <div className="mt-4 border-t border-emerald-200 pt-4 leading-6">
                  <p className="font-semibold">Observed Evidence</p>
                  {offlineRecovery.recoveryAnalysis.observedChanges.map((item) => (
                    <p key={item}>{item}</p>
                  ))}
                  <p className="mt-3 font-semibold">Clinical Reasoning</p>
                  <p>{offlineRecovery.recoveryAnalysis.reasoning}</p>
                  <p className="mt-3 font-semibold">Clinical Conclusion</p>
                  <p>{offlineRecovery.recoveryAnalysis.conclusion}</p>
                </div>
              )}
            </div>
          )}
        </article>
      )}
      {showAmbulance && (
        <article className="dashboard-card p-5 sm:p-7 lg:col-span-12">
          <p className="text-xs font-black uppercase tracking-[0.16em] text-orange-600">
            Demo Ambulance Network
          </p>
          <div className="mt-2 flex flex-wrap items-end justify-between gap-3">
            <div>
              <h2 className="text-3xl font-black tracking-tight text-slate-950">
                Ambulance Dashboard
              </h2>
              <p className="mt-2 text-sm text-slate-600">Emergency transport coordination</p>
            </div>
            <span
              className={`rounded-full px-3 py-1.5 text-xs font-bold ${ambulance ? 'bg-emerald-50 text-emerald-800' : 'bg-slate-100 text-slate-700'}`}
            >
              {ambulance ? 'Assigned' : 'Awaiting assignment'}
            </span>
          </div>
          {ambulance ? (
            <dl className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <div className="metric-tile">
                <dt className="metric-label">Ambulance</dt>
                <dd className="metric-value">{String(ambulance.id)}</dd>
              </div>
              <div className="metric-tile">
                <dt className="metric-label">Status</dt>
                <dd className="metric-value">Assigned</dd>
              </div>
              <div className="metric-tile">
                <dt className="metric-label">ETA</dt>
                <dd className="metric-value">{String(ambulance.eta)} min</dd>
              </div>
              <div className="metric-tile">
                <dt className="metric-label">Distance</dt>
                <dd className="metric-value">{String(ambulance.distance)} km</dd>
              </div>
            </dl>
          ) : (
            <p className="mt-6 rounded-2xl border border-slate-200 bg-slate-50 p-5 text-sm leading-6 text-slate-700">
              Available ambulances are being matched by the active care plan.
            </p>
          )}
        </article>
      )}
      {showCaregiver && (
        <article className="dashboard-card p-5 sm:p-7 lg:col-span-12">
          <p className="text-xs font-black uppercase tracking-[0.16em] text-violet-600">
            Demo Family Portal
          </p>
          <div className="mt-2 flex flex-wrap items-end justify-between gap-3">
            <div>
              <h2 className="text-3xl font-black tracking-tight text-slate-950">
                Caregiver Dashboard
              </h2>
              <p className="mt-2 text-sm text-slate-600">
                Clear requests and decisions for the family
              </p>
            </div>
            <span className="rounded-full bg-violet-50 px-3 py-1.5 text-xs font-bold text-violet-800">
              {activePlan?.status ?? 'Waiting'}
            </span>
          </div>
          {doctorOffer && (
            <section className="mt-6 overflow-hidden rounded-2xl border-2 border-emerald-200 bg-emerald-50 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-emerald-200 bg-emerald-100 px-5 py-3">
                <p className="text-xs font-black uppercase tracking-[0.16em] text-emerald-900">
                  Updated Doctor Offer
                </p>
                <span className="rounded-full bg-white px-3 py-1 text-xs font-black text-emerald-900 shadow-sm">
                  {activePlan?.status === 'WAITING_APPROVAL'
                    ? 'Awaiting caregiver approval'
                    : 'Care plan updated'}
                </span>
              </div>
              <div className="p-5 sm:p-6">
                <h3 className="text-3xl font-black tracking-tight text-emerald-950">
                  {doctorOffer.name} selected
                </h3>
                <div className="mt-5 grid gap-3 sm:grid-cols-3">
                  <div className="rounded-xl bg-white p-4 shadow-sm">
                    <p className="text-xs font-bold uppercase tracking-wide text-slate-500">Consultation fee</p>
                    <p className="mt-1 text-xl font-black text-slate-950">{doctorOffer.fee}</p>
                  </div>
                  <div className="rounded-xl bg-white p-4 shadow-sm">
                    <p className="text-xs font-bold uppercase tracking-wide text-slate-500">Availability</p>
                    <p className="mt-1 text-xl font-black text-slate-950">{doctorOffer.availability}</p>
                  </div>
                  <div className="rounded-xl bg-white p-4 shadow-sm">
                    <p className="text-xs font-bold uppercase tracking-wide text-slate-500">Preference</p>
                    <p className="mt-1 text-xl font-black text-slate-950">{doctorOffer.gender}</p>
                  </div>
                </div>
                <p className="mt-5 text-sm leading-6 text-emerald-950">{doctorOffer.detail}</p>
              </div>
            </section>
          )}
          <div className="mt-6 rounded-2xl border border-violet-100 bg-violet-50 p-5 text-sm leading-6">
            <p>
              <strong>Current AI Request:</strong>{' '}
              {approval?.message ?? activePlan?.goal ?? 'Waiting for the AI assessment.'}
            </p>
            <p className="mt-1">
              <strong>Execution Progress:</strong> {activePlan?.status ?? 'Not started'}
            </p>
          </div>
          <div className="mt-5 max-h-48 space-y-2 overflow-y-auto rounded-2xl border border-slate-200 bg-slate-50 p-4 text-sm leading-6">
            {conversation.map((message, index) => (
              <p key={`${message}-${index}`}>{message}</p>
            ))}
            {!conversation.length && <p>Waiting for an AI update.</p>}
          </div>
          {approval ? (
            <div className="mt-5 rounded-2xl border border-violet-200 bg-violet-50 p-5 text-sm">
              <p className="font-semibold leading-6">{approval.message}</p>
              <div className="mt-4 flex flex-wrap gap-2">
                <button
                  className="rounded-xl bg-emerald-700 px-4 py-2 text-sm font-bold text-white shadow-sm hover:bg-emerald-800"
                  onClick={() => sendCaregiverMessage('Approve')}
                >
                  Approve
                </button>
                <button
                  className="rounded-xl bg-slate-700 px-4 py-2 text-sm font-bold text-white shadow-sm hover:bg-slate-800"
                  onClick={() => sendCaregiverMessage('Reject')}
                >
                  Reject
                </button>
              </div>
            </div>
          ) : (
            <p className="mt-5 rounded-xl bg-slate-50 px-4 py-3 text-sm text-slate-600">
              No approval is currently required.
            </p>
          )}
          <form
            className="mt-5 rounded-2xl border border-slate-200 p-4 sm:p-5"
            onSubmit={(event) => {
              event.preventDefault()
              sendCaregiverMessage(caregiverMessage)
            }}
          >
            <label className="block text-sm font-bold text-slate-800" htmlFor="caregiver-message">
              Caregiver message
            </label>
            <textarea
              id="caregiver-message"
              className="mt-2 min-h-24 w-full rounded-xl border border-slate-300 p-3 text-sm leading-6 shadow-sm"
              value={caregiverMessage}
              onChange={(event) => setCaregiverMessage(event.target.value)}
              placeholder="Example: Female doctor under 800, no ambulance yet."
            />
            <button
              className="mt-3 rounded-xl bg-slate-900 px-4 py-2.5 text-sm font-bold text-white shadow-sm hover:bg-slate-800"
              type="submit"
            >
              Send to Planner
            </button>
          </form>
        </article>
      )}
    </section>
  )
}
