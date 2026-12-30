import { bffRequest } from '@/lib/api/bff-client'

import {
  memoryConfirmBodySchema,
  memoryConfirmResultSchema,
  memoryListDataSchema,
  memoryRevokeBodySchema,
  memoryRevokeResultSchema,
  type MemoryConfirmBody,
  type MemoryConfirmResult,
  type MemoryListData,
  type MemoryRevokeBody,
  type MemoryRevokeResult,
} from '../schemas/memory.schema'

export async function listMemories(workspaceSlug: string): Promise<MemoryListData> {
  const search = new URLSearchParams({ workspace_slug: workspaceSlug })
  const data = await bffRequest<unknown>(`/bff/memory?${search.toString()}`, {
    method: 'GET',
    redirectOnUnauthorized: true,
  })
  return memoryListDataSchema.parse(data)
}

export async function confirmPreference(
  body: MemoryConfirmBody,
  idempotencyKey: string,
): Promise<MemoryConfirmResult> {
  const payload = memoryConfirmBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/memory/requests', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return memoryConfirmResultSchema.parse(data)
}

export async function revokePreference(
  memoryId: string,
  body: MemoryRevokeBody,
  idempotencyKey: string,
): Promise<MemoryRevokeResult> {
  const payload = memoryRevokeBodySchema.parse(body)
  const data = await bffRequest<unknown>(
    `/bff/memory/${encodeURIComponent(memoryId)}/revoke`,
    {
      method: 'POST',
      body: payload,
      headers: { 'Idempotency-Key': idempotencyKey },
      redirectOnUnauthorized: true,
    },
  )
  return memoryRevokeResultSchema.parse(data)
}
