import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MockWebSocket } from '@/test/mock-websocket'
import { useAppStore } from '@/store/app-store'
import { FoundationPage } from './FoundationPage'

vi.mock('@/features/sensor/use-sensor-stream', () => ({
  useSensorStream: () => 'connected',
}))

beforeEach(() => {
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
              provider: 'openai',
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
        : path.includes('/clinical-assessment')
          ? {
              assessment: {
                riskLevel: path.includes('emergency-pregnancy') ? 'EMERGENCY' : 'LOW',
                confidence: 91,
                summary: 'Assessment uses the supplied demo scenario and sensor context.',
                reasoningSteps: [
                  'Review the supplied sensor values.',
                  'Review the selected demo patient.',
                  'Use the supplied clinical guidance.',
                ],
                evidence: ['Demo Patient Profile', 'Current Sensor Data'],
                recommendation: 'Continue clinician-led assessment using the supplied guidance.',
              },
              inputContext: { patient: { label: 'Healthy Pregnancy' }, recentSensorEvents: [] },
              generatedAt: '2026-01-01T00:00:00Z',
            }
          : path.includes('/cloud-status')
            ? path.includes('simulate_failure=true')
              ? { mode: 'OFFLINE', apiReachable: false, latencyMs: null, retryCount: 2 }
              : { mode: 'CLOUD', apiReachable: true, latencyMs: 20, retryCount: 0 }
            : path.endsWith('/history')
              ? []
              : {
                  id: 1,
                  timestamp: '2026-01-01T00:00:00Z',
                  patientId: 'patient-demo-001',
                  heartRate: 72,
                  temperature: 36.8,
                  motion: 0.2,
                  emgScore: 0.5,
                  createdAt: '2026-01-01T00:00:00Z',
                }
      return new Response(JSON.stringify(body), { status: 200 })
    }),
  )
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

describe('FoundationPage', () => {
  it('renders the application foundation message', async () => {
    const { rerender } = render(
      <QueryClientProvider client={new QueryClient()}>
        <FoundationPage />
      </QueryClientProvider>,
    )

    expect(await screen.findByText('Live Sensor Monitor')).toBeInTheDocument()
    expect(await screen.findByText('Mother View')).toBeInTheDocument()
    expect(screen.getByLabelText('Sensor Mode')).toHaveValue('live')
    expect(screen.queryByText('AI Clinical Assessment')).not.toBeInTheDocument()
    expect(screen.queryByText('Execution Graph')).not.toBeInTheDocument()

    fireEvent.change(screen.getByLabelText('Sensor Mode'), {
      target: { value: 'emergency' },
    })
    expect(
      screen.getByText('Emergency workflow is active across every stakeholder view.'),
    ).toBeInTheDocument()

    rerender(
      <QueryClientProvider client={new QueryClient()}>
        <FoundationPage view="judge" />
      </QueryClientProvider>,
    )
    fireEvent.change(screen.getByLabelText('Demo Network Mode'), {
      target: { value: 'weak' },
    })
    expect(screen.getByText('Retry Cloud')).toBeInTheDocument()
    expect(
      screen.getByText('Latency high but acceptable; cloud responded after retry.'),
    ).toBeInTheDocument()
  })

  it('keeps shared execution state when the stakeholder view changes', async () => {
    useAppStore.setState({
      sensorMode: 'live',
      simulateFailure: false,
      scenario: 'healthy-pregnancy',
      toolEvents: ['generate_report: Report generated'],
      plan: {
        id: 'plan-persisted',
        goal: 'Coordinate emergency care',
        owner: 'AI Agent',
        status: 'RUNNING',
        tasks: [],
        currentTask: 'generate_report',
        alternativeStrategy: null,
        currentConstraints: {},
        executionGraph: ['Planning', 'Report generation'],
      },
    })
    const { rerender } = render(
      <QueryClientProvider client={new QueryClient()}>
        <FoundationPage view="mother" />
      </QueryClientProvider>,
    )

    rerender(
      <QueryClientProvider client={new QueryClient()}>
        <FoundationPage view="judge" />
      </QueryClientProvider>,
    )

    expect(await screen.findByText('Judge View')).toBeInTheDocument()
    expect(screen.getByText('generate_report: Report generated')).toBeInTheDocument()
    expect(screen.getByText('Coordinate emergency care')).toBeInTheDocument()
  })
})
