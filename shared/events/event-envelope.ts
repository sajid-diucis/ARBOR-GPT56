export type EventEnvelope<TPayload> = Readonly<{
  id: string
  type: string
  occurredAt: string
  payload: TPayload
}>
