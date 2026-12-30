import { z } from 'zod'

import { knowledgeWorkspaceSlugSchema } from '@/features/knowledge/schemas/knowledge.schema'

export const knowledgeGraphLinkBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    product_id: z.uuid('ID produk tidak valid'),
    version_id: z.uuid('ID versi pengetahuan tidak valid'),
  })
  .strict()

export const knowledgeGraphLinkResultSchema = z.object({
  id: z.uuid(),
  workspace_slug: z.string().min(1),
  product_id: z.uuid(),
  version_id: z.uuid(),
  document_id: z.uuid(),
  digest: z.string().regex(/^[0-9a-f]{64}$/),
  status: z.string().min(1),
})

export const knowledgeGraphResolveBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    version_id: z.uuid('ID versi sumber tidak valid'),
    candidate_ids: z.array(z.uuid('ID kandidat tidak valid')).min(2, 'Minimal dua kandidat'),
    selected_id: z.uuid('ID produk terpilih tidak valid'),
  })
  .strict()

export type KnowledgeGraphLinkBody = z.infer<typeof knowledgeGraphLinkBodySchema>
export type KnowledgeGraphLinkResult = z.infer<typeof knowledgeGraphLinkResultSchema>
export type KnowledgeGraphResolveBody = z.infer<typeof knowledgeGraphResolveBodySchema>
export type KnowledgeGraphResolveResult = KnowledgeGraphLinkResult
