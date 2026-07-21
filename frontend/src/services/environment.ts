import { z } from 'zod'

const environmentSchema = z.object({
  VITE_API_BASE_URL: z.url().default('http://localhost:8000'),
  VITE_WS_BASE_URL: z.url().default('ws://localhost:8000'),
})

export const environment = environmentSchema.parse(import.meta.env)
