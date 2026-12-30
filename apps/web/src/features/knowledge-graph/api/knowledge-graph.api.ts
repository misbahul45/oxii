import { bffRequest } from '@/lib/api/bff-client'

import {
  knowledgeGraphLinkBodySchema,
  knowledgeGraphLinkResultSchema,
  knowledgeGraphResolveBodySchema,
  type KnowledgeGraphLinkBody,
  type KnowledgeGraphLinkResult,
  type KnowledgeGraphResolveBody,
  type KnowledgeGraphResolveResult,
} from '../schemas/knowledge-graph.schema'

export async function linkProduct(
  body: KnowledgeGraphLinkBody,
  idempotencyKey: string,
): Promise<KnowledgeGraphLinkResult> {
  const payload = knowledgeGraphLinkBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/knowledge-graph/requests', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return knowledgeGraphLinkResultSchema.parse(data)
}

export async function resolveEntity(
  body: KnowledgeGraphResolveBody,
  idempotencyKey: string,
): Promise<KnowledgeGraphResolveResult> {
  const payload = knowledgeGraphResolveBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/knowledge-graph/entities/resolve', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return knowledgeGraphLinkResultSchema.parse(data)
}
