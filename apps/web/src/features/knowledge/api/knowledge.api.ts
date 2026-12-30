import { bffRequest } from '@/lib/api/bff-client'

import {
  knowledgeArchiveBodySchema,
  knowledgeArchiveResultSchema,
  knowledgeDocumentListDataSchema,
  knowledgePublishBodySchema,
  knowledgePublishResultSchema,
  knowledgeSourceSchema,
  knowledgeVersionIdSchema,
  knowledgeVersionListDataSchema,
  type KnowledgeArchiveBody,
  type KnowledgeArchiveResult,
  type KnowledgeDocumentListData,
  type KnowledgePublishBody,
  type KnowledgePublishResult,
  type KnowledgeSource,
  type KnowledgeVersionListData,
} from '../schemas/knowledge.schema'

export async function listKnowledgeDocuments(params: {
  workspaceSlug: string
  query?: string
  limit?: number
  offset?: number
}): Promise<KnowledgeDocumentListData> {
  const search = new URLSearchParams({ workspace_slug: params.workspaceSlug })
  if (params.query) search.set('q', params.query)
  if (params.limit !== undefined) search.set('limit', String(params.limit))
  if (params.offset !== undefined) search.set('offset', String(params.offset))
  const data = await bffRequest<unknown>(`/bff/knowledge/documents?${search.toString()}`, {
    method: 'GET',
    redirectOnUnauthorized: true,
  })
  return knowledgeDocumentListDataSchema.parse(data)
}

export async function publishKnowledgeRevision(
  body: KnowledgePublishBody,
  idempotencyKey: string,
): Promise<KnowledgePublishResult> {
  const payload = knowledgePublishBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/knowledge/requests', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return knowledgePublishResultSchema.parse(data)
}

export async function listKnowledgeVersions(
  documentId: string,
  workspaceSlug: string,
): Promise<KnowledgeVersionListData> {
  const validId = knowledgeVersionIdSchema.parse(documentId)
  const search = new URLSearchParams({ workspace_slug: workspaceSlug })
  const data = await bffRequest<unknown>(
    `/bff/knowledge/documents/${encodeURIComponent(validId)}/versions?${search.toString()}`,
    {
      method: 'GET',
      redirectOnUnauthorized: true,
    },
  )
  return knowledgeVersionListDataSchema.parse(data)
}

export async function archiveKnowledgeVersion(
  body: KnowledgeArchiveBody,
  idempotencyKey: string,
): Promise<KnowledgeArchiveResult> {
  const payload = knowledgeArchiveBodySchema.parse(body)
  const data = await bffRequest<unknown>(
    `/bff/knowledge/documents/${encodeURIComponent(payload.document_id)}/archive`,
    {
      method: 'POST',
      body: payload,
      headers: { 'Idempotency-Key': idempotencyKey },
      redirectOnUnauthorized: true,
    },
  )
  return knowledgeArchiveResultSchema.parse(data)
}

export async function getKnowledgeSource(
  versionId: string,
  workspaceSlug: string,
): Promise<KnowledgeSource> {
  const validId = knowledgeVersionIdSchema.parse(versionId)
  const search = new URLSearchParams({ workspace_slug: workspaceSlug })
  const data = await bffRequest<unknown>(
    `/bff/knowledge/versions/${encodeURIComponent(validId)}?${search.toString()}`,
    {
      method: 'GET',
      redirectOnUnauthorized: true,
    },
  )
  return knowledgeSourceSchema.parse(data)
}
