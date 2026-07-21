import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { act, cleanup, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MockWebSocket } from '@/test/mock-websocket'
import { SensorDashboard } from './SensorDashboard'

const event = {
  type: 'sensor_event',
  payload: {
    id: 2,
    timestamp: '2026-01-01T00:00:00Z',
    patientId: 'patient-demo-001',
    heartRate: 73,
    temperature: 36.8,
    motion: 0.2,
    emgScore: 0.5,
    createdAt: '2026-01-01T00:00:00Z',
  },
}

describe('SensorDashboard', () => {
  let assessmentRequests = 0

  beforeEach(() => {
    vi.useFakeTimers()
    MockWebSocket.reset()
    vi.stubGlobal('WebSocket', MockWebSocket)
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: URL | string) => {
        const path = input.toString()
        const body = path.endsWith('/health')
          ? {
              status: 'ok',
              database: 'connected',
              ai: {
                provider: 'qwen',
                connected: true,
                latency_ms: 20,
                configuration_valid: true,
                retry_count: 0,
                current_mode: 'online',
                internet: 'online',
                api_reachable: true,
                error_type: null,
              },
            }
          : path.includes('/cloud-status')
            ? { mode: 'CLOUD', apiReachable: true, latencyMs: 20, retryCount: 0 }
            : path.includes('/clinical-assessment')
              ? {
                  assessment: {
                    riskLevel: 'LOW',
                    confidence: 90,
                    summary: 'Supplied context reviewed.',
                    reasoningSteps: [
                      'Sensors reviewed.',
                      'Profile reviewed.',
                      'Guidance reviewed.',
                    ],
                    evidence: ['Demo Patient Profile', 'Current Sensor Data'],
                    recommendation: 'Continue clinician-led assessment.',
                  },
                  inputContext: { recentSensorEvents: [] },
                  generatedAt: '2026-01-01T00:00:00Z',
                }
              : path.endsWith('/history')
                ? []
                : { ...event.payload, id: 1 }
        if (path.includes('/clinical-assessment')) assessmentRequests += 1
        return new Response(JSON.stringify(body), { status: 200 })
      }),
    )
    assessmentRequests = 0
  })

  afterEach(() => {
    cleanup()
    vi.useRealTimers()
    vi.unstubAllGlobals()
  })

  it('recovers dashboard updates and regenerates the assessment after reconnect', async () => {
    render(
      <QueryClientProvider client={new QueryClient()}>
        <SensorDashboard />
      </QueryClientProvider>,
    )

    await act(async () => {
      await Promise.resolve()
      await Promise.resolve()
      await Promise.resolve()
    })
    const initialAssessmentRequests = assessmentRequests

    act(() => MockWebSocket.instances[0].open())
    act(() => MockWebSocket.instances[0].disconnect())
    act(() => vi.advanceTimersByTime(1000))
    act(() => MockWebSocket.instances[2].open())
    act(() => MockWebSocket.instances[2].receive(event))
    await act(async () => {
      await Promise.resolve()
      await Promise.resolve()
    })

    expect(screen.getByText('73 bpm')).toBeInTheDocument()
    expect(screen.getAllByText('connected')).toHaveLength(1)
    expect(assessmentRequests).toBeGreaterThan(initialAssessmentRequests)
  })
})
