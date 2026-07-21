import { z } from 'zod'
import { sensorEventSchema, type SensorEvent } from '../validation/sensor-event.js'

export type SensorEventMessage = Readonly<{
  type: 'sensor_event'
  payload: SensorEvent
}>

export const sensorEventMessageSchema = z.object({
  type: z.literal('sensor_event'),
  payload: sensorEventSchema,
})
