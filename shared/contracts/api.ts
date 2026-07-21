export type ApiError = Readonly<{
  code: string
  message: string
  correlationId: string
}>
