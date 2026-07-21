import { act, cleanup, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MockWebSocket } from '@/test/mock-websocket'
import { useSensorStream } from './use-sensor-stream'

const event = {
  type: 'sensor_event',
  payload: {
    id: 1,
    timestamp: '2026-01-01T00:00:00Z',
    patientId: 'patient-demo-001',
    heartRate: 72,
    temperature: 36.8,
    motion: 0.2,
    emgScore: 0.5,
    createdAt: '2026-01-01T00:00:00Z',
  },
}

function StreamHarness({ onEvent }: { onEvent: (item: typeof event.payload) => void }) {
  const status = useSensorStream(onEvent)
  return <span>{status}</span>
}

describe('useSensorStream', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    MockWebSocket.reset()
    vi.stubGlobal('WebSocket', MockWebSocket)
  })

  afterEach(() => {
    cleanup()
    vi.useRealTimers()
    vi.unstubAllGlobals()
  })

  it('reconnects and delivers events after a disconnection', () => {
    const onEvent = vi.fn()
    render(<StreamHarness onEvent={onEvent} />)

    act(() => MockWebSocket.instances[0].open())
    expect(screen.getAllByText('connected')).toHaveLength(1)

    act(() => MockWebSocket.instances[0].disconnect())
    expect(screen.getByText('disconnected')).toBeInTheDocument()

    act(() => vi.advanceTimersByTime(1000))
    act(() => MockWebSocket.instances[1].open())
    act(() => MockWebSocket.instances[1].receive(event))

    expect(onEvent).toHaveBeenCalledWith(event.payload)
    expect(screen.getByText('connected')).toBeInTheDocument()
  })

  it('ignores malformed messages while keeping the connection active', () => {
    const onEvent = vi.fn()
    const warning = vi.spyOn(console, 'warn').mockImplementation(() => undefined)
    render(<StreamHarness onEvent={onEvent} />)

    act(() => MockWebSocket.instances[0].open())
    act(() => MockWebSocket.instances[0].receive('{not json'))
    act(() => MockWebSocket.instances[0].receive({ type: 'sensor_event', payload: {} }))

    expect(onEvent).not.toHaveBeenCalled()
    expect(screen.getByText('connected')).toBeInTheDocument()
    expect(warning).toHaveBeenCalledTimes(2)
  })
})
