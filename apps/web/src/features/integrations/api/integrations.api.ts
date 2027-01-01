import { bffRequest } from '@/lib/api/bff-client'

import {
  connectIntegrationBodySchema,
  disconnectIntegrationBodySchema,
  integrationConnectionSchema,
  integrationIdSchema,
  integrationListDataSchema,
  integrationMutationDataSchema,
  integrationProviderListDataSchema,
  integrationQuerySchema,
  integrationRequestLookupSchema,
  requestIdSchema,
  type ConnectIntegrationBody,
  type DisconnectIntegrationBody,
  type IntegrationConnection,
  type IntegrationMutation,
  type IntegrationProvider,
} from '../schemas/integrations.schema'

function slugQuery(workspaceSlug: string): string {
  const parsed = integrationQuerySchema.parse({ workspace_slug: workspaceSlug })
  return `?workspace_slug=${encodeURIComponent(parsed.workspace_slug)}`
}

export async function listIntegrationProviders(): Promise<IntegrationProvider[]> {
  const data = await bffRequest<unknown>('/bff/integrations/providers', {
    method: 'GET',
    redirectOnUnauthorized: true,
  })
  return integrationProviderListDataSchema.parse(data).items
}

export async function listIntegrationConnections(
  workspaceSlug: string,
): Promise<IntegrationConnection[]> {
  const data = await bffRequest<unknown>(`/bff/integrations${slugQuery(workspaceSlug)}`, {
    method: 'GET',
    redirectOnUnauthorized: true,
  })
  return integrationListDataSchema.parse(data).items
}

export async function getIntegrationConnection(
  workspaceSlug: string,
  integrationId: string,
): Promise<IntegrationConnection> {
  const validId = integrationIdSchema.parse(integrationId)
  const data = await bffRequest<unknown>(
    `/bff/integrations/${encodeURIComponent(validId)}${slugQuery(workspaceSlug)}`,
    { method: 'GET', redirectOnUnauthorized: true },
  )
  return integrationConnectionSchema.parse(data)
}

export async function lookupIntegrationRequest(workspaceSlug: string, requestId: string) {
  const validRequestId = requestIdSchema.parse(requestId)
  const data = await bffRequest<unknown>(
    `/bff/integrations/requests/${encodeURIComponent(validRequestId)}${slugQuery(workspaceSlug)}`,
    { method: 'GET', redirectOnUnauthorized: true },
  )
  return integrationRequestLookupSchema.parse(data)
}

export async function connectIntegration(
  body: ConnectIntegrationBody,
  idempotencyKey: string,
): Promise<IntegrationMutation> {
  const payload = connectIntegrationBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/integrations/requests', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return integrationMutationDataSchema.parse(data)
}

export async function disconnectIntegration(
  workspaceSlug: string,
  integrationId: string,
  body: Omit<DisconnectIntegrationBody, 'workspace_slug'>,
  idempotencyKey: string,
): Promise<IntegrationMutation> {
  const validId = integrationIdSchema.parse(integrationId)
  const payload = disconnectIntegrationBodySchema.parse({
    workspace_slug: workspaceSlug,
    ...body,
  })
  const data = await bffRequest<unknown>(
    `/bff/integrations/${encodeURIComponent(validId)}/disconnect`,
    {
      method: 'POST',
      body: payload,
      headers: { 'Idempotency-Key': idempotencyKey },
      redirectOnUnauthorized: true,
    },
  )
  return integrationMutationDataSchema.parse(data)
}
