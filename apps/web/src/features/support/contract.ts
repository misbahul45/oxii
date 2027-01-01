import { z } from 'zod'

const id = z.uuid(),
  text = z.string().trim().min(1),
  reason = text.max(500)
const ticket = z.object({
  ticket_id: id,
  subject: text,
  status: text,
  incident_code: text,
  message_count: z.number(),
})
const grant = z.object({
  grant_id: id,
  request_id: id,
  status: text,
  reason: text,
  owner_approved: z.boolean(),
  expires_at: z.string().nullable(),
})
const account = z.object({ user_id: id, email: text, role: text, status: text, tenant_slug: text })
const adjustment = z.object({
  action_id: id,
  reason: text,
  target_id: z.string().nullable(),
  occurred_at: text,
})
const page = <T extends z.ZodType>(row: T) => z.object({ items: z.array(row), total: z.number() })
export const lists = {
  support: page(ticket),
  tickets: page(ticket),
  accounts: page(account),
  requests: page(grant),
  adjustments: page(adjustment),
}
export type Section = keyof typeof lists
export const detail = z.object({
  ticket_id: id,
  subject: text,
  description: z.string(),
  redacted_summary: z.string().nullable(),
  messages: z.array(z.object({ message_id: id, body: text, author_role: text })),
})
export const command = z.discriminatedUnion('operation', [
  z.strictObject({
    operation: z.literal('open'),
    subject: text.max(200),
    incident_code: text.max(64),
    description: text,
    category: z.enum(['account', 'bug', 'billing', 'data', 'other']),
    support_access_reason: reason.optional(),
  }),
  z.strictObject({ operation: z.literal('redact'), ticket_id: id, redacted_summary: text }),
  z.strictObject({ operation: z.literal('permit'), ticket_id: id, reason }),
  z.strictObject({ operation: z.literal('reply'), ticket_id: id, body: text }),
  z.strictObject({
    operation: z.literal('review'),
    grant_id: id,
    reason,
    expires_at: z.iso.datetime(),
  }),
  z.strictObject({ operation: z.literal('revoke'), grant_id: id, request_id: id }),
  z.strictObject({ operation: z.enum(['suspend', 'restore']), user_id: id, reason }),
  z.strictObject({
    operation: z.literal('adjust'),
    target_type: z.literal('subscription'),
    target_id: id,
    field: z.enum(['status', 'period_end']),
    expected_before: text,
    new_value: text,
    reason,
  }),
])
export type Command = z.infer<typeof command>
export function destination(input: Command): [string, object] {
  switch (input.operation) {
    case 'open':
      return [
        '/support/requests',
        {
          subject: input.subject,
          category: input.category,
          incident_code: input.incident_code,
          description: input.description,
          support_access_reason: input.support_access_reason,
        },
      ]
    case 'redact':
      return [
        '/support/tickets/' + input.ticket_id + '/redactions',
        { redacted_summary: input.redacted_summary },
      ]
    case 'permit':
      return ['/support/access-requests', { ticket_id: input.ticket_id, reason: input.reason }]
    case 'reply':
      return ['/admin/tickets/' + input.ticket_id + '/replies', { body: input.body }]
    case 'review':
      return [
        '/administration/requests',
        { grant_id: input.grant_id, reason: input.reason, expires_at: input.expires_at },
      ]
    case 'revoke':
      return [
        '/admin/support-grants/' + input.grant_id + '/revoke',
        { request_id: input.request_id },
      ]
    case 'suspend':
    case 'restore':
      return ['/admin/accounts/' + input.user_id + '/' + input.operation, { reason: input.reason }]
    case 'adjust':
      return [
        '/admin/adjustments',
        {
          target_type: input.target_type,
          target_id: input.target_id,
          field: input.field,
          expected_before: input.expected_before,
          new_value: input.new_value,
          reason: input.reason,
        },
      ]
  }
}
