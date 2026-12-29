import { z } from 'zod'

export const sessionRevokeBodySchema = z.object({ session_id: z.uuid() }).strict()

const isoDateTime = z.iso.datetime({ offset: true })

export const sessionSummarySchema = z
  .object({
    id: z.uuid(),
    created_at: isoDateTime,
    expires_at: isoDateTime,
    current: z.boolean(),
  })
  .strict()

export const sessionListResultSchema = z
  .object({ sessions: z.array(sessionSummarySchema) })
  .strict()

export const accountDeactivateResultSchema = z.object({
  status: z.literal('deactivated'),
  retention_days: z.number().int().nonnegative(),
})

export const sessionRevokeResultSchema = z.object({
  session_id: z.uuid(),
  revoked: z.literal(true),
})

export type SessionSummary = z.infer<typeof sessionSummarySchema>
export type SessionListResult = z.infer<typeof sessionListResultSchema>
export type SessionRevokeInput = z.infer<typeof sessionRevokeBodySchema>
export type AccountDeactivateResult = z.infer<typeof accountDeactivateResultSchema>
export type SessionRevokeResult = z.infer<typeof sessionRevokeResultSchema>
