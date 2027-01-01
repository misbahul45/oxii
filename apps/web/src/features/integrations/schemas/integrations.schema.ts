import { z } from 'zod'

export const INTEGRATION_STATES = ['pending', 'connected', 'disconnected'] as const

export type IntegrationState = (typeof INTEGRATION_STATES)[number]

export const workspaceSlugSchema = z.string().trim().min(1).max(100)

export const integrationIdSchema = z.uuid()

export const requestIdSchema = z
  .string()
  .trim()
  .min(8)
  .max(128)
  .regex(/^[A-Za-z0-9_-]+$/, 'Request ID hanya boleh berisi huruf, angka, - dan _')

export const integrationProviderSchema = z.object({
  provider: z.string(),
  label: z.string(),
  description: z.string(),
  read_scopes: z.array(z.string()),
  write_scopes: z.array(z.string()),
  requested_scopes: z.array(z.string()),
  consent_purpose: z.string(),
})

export type IntegrationProvider = z.infer<typeof integrationProviderSchema>

export const integrationConsentSchema = z
  .object({
    purpose: z.string(),
    decision: z.string(),
    consent_id: z.uuid().nullable(),
    policy_version: z.string(),
    version: z.number().int(),
    withdrawn_at: z.string().nullable(),
  })
  .nullable()

export const integrationConnectionSchema = z.object({
  integration_id: integrationIdSchema,
  provider: z.string(),
  external_account_ref: z.string(),
  state: z.enum(INTEGRATION_STATES),
  status: z.enum(INTEGRATION_STATES).optional(),
  scopes: z.array(z.string()),
  requested_scopes: z.array(z.string()),
  pending_reason: z.string().nullable(),
  consent: integrationConsentSchema,
  secret_ref: z.string().nullable(),
  credential_revoked_at: z.string().nullable(),
  connected_by: z.string().nullable(),
  connected_at: z.string().nullable(),
  disconnected_at: z.string().nullable(),
  version: z.number().int(),
})

export type IntegrationConnection = z.infer<typeof integrationConnectionSchema>

export const integrationListDataSchema = z.object({
  items: z.array(integrationConnectionSchema),
  total: z.number().int(),
})

export const integrationProviderListDataSchema = z.object({
  items: z.array(integrationProviderSchema),
  total: z.number().int(),
})

export const integrationMutationDataSchema = integrationConnectionSchema.extend({
  status: z.enum(INTEGRATION_STATES),
  reason: z.string().nullable().optional(),
  detail: z.array(z.string()).optional(),
  request_id: z.string().nullable(),
  credential_revoked: z.boolean().optional(),
  sync_status: z.string().optional(),
})

export type IntegrationMutation = z.infer<typeof integrationMutationDataSchema>

export const integrationRequestLookupSchema = z.object({
  request_id: z.string().nullable(),
  integration_id: integrationIdSchema,
  provider: z.string(),
  status: z.string(),
  reason: z.string().nullable().optional(),
  version: z.number().int().optional(),
})

export const connectIntegrationBodySchema = z.strictObject({
  workspace_slug: workspaceSlugSchema,
  provider: z.string().trim().min(1).max(64),
  external_account_ref: z.string().trim().min(1).max(200),
  scopes: z.array(z.string().trim().min(1).max(64)).max(16).default([]),
  expected_version: z.number().int().min(1).optional(),
})

export type ConnectIntegrationBody = z.infer<typeof connectIntegrationBodySchema>

export const disconnectIntegrationBodySchema = z.strictObject({
  workspace_slug: workspaceSlugSchema,
  expected_version: z.number().int().min(1),
})

export type DisconnectIntegrationBody = z.infer<typeof disconnectIntegrationBodySchema>

export const integrationQuerySchema = z.strictObject({
  workspace_slug: workspaceSlugSchema,
})
