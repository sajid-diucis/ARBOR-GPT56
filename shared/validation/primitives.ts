import { z } from 'zod'

export const identifierSchema = z.string().trim().min(1)
export const nonEmptyStringSchema = z.string().trim().min(1)
