import { useEffect, useState } from 'react'
import { sensorEventMessageSchema, type SensorEvent } from '@carebridge/shared'
import { environment } from '@/services/environment'

type StreamStatus = 'connecting' | 'connected' | 'disconnected'

export function useSensorStream(onEvent: (event: SensorEvent) => void): StreamStatus {
  const [status, setStatus] = useState<StreamStatus>('connecting')
  useEffect(() => {
    let socket: WebSocket | undefined
    let timer: number | undefined
    let active = true
    const connect = () => {
      setStatus('connecting')
      socket = new WebSocket(new URL('/ws/sensors', environment.VITE_WS_BASE_URL))
      socket.onopen = () => setStatus('connected')
      socket.onmessage = (message) => {
        try {
          const parsed = sensorEventMessageSchema.safeParse(JSON.parse(message.data))
          if (!parsed.success) {
            console.warn('Ignoring invalid sensor WebSocket payload.', parsed.error.issues)
            return
          }
          onEvent(parsed.data.payload)
        } catch (error) {
          console.warn('Ignoring malformed sensor WebSocket message.', error)
        }
      }
      socket.onclose = () => {
        setStatus('disconnected')
        if (active) timer = window.setTimeout(connect, 1000)
      }
    }
    connect()
    return () => {
      active = false
      if (timer) window.clearTimeout(timer)
      socket?.close()
    }
  }, [onEvent])
  return status
}
