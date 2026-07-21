import { z } from 'zod'

export const sensorEventSchema = z.object({
  id: z.number().int().positive(),
  timestamp: z.string().datetime(),
  patientId: z.string().min(1),
  heartRate: z.number().int().nonnegative(),
  temperature: z.number(),
  motion: z.number().nonnegative(),
  emgScore: z.number().nonnegative(),
  createdAt: z.string().datetime(),
})

export type SensorEvent = Readonly<z.infer<typeof sensorEventSchema>>
