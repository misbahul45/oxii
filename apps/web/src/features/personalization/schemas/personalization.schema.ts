import { z } from 'zod'

import { knowledgeWorkspaceSlugSchema } from '@/features/knowledge/schemas/knowledge.schema'

export const PERSONALIZATION_CARDS = [
  'overview',
  'sales',
  'inventory',
  'finance',
  'proactive',
  'learning',
] as const

export const personalizationPreferencesSchema = z.object({
  user_id: z.uuid(),
  workspace_slug: z.string().min(1),
  card_order: z.array(z.enum(PERSONALIZATION_CARDS)),
  density: z.enum(['comfortable', 'compact']),
  version: z.number().int().min(1),
})

export const personalizationSaveBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    card_order: z.array(z.enum(PERSONALIZATION_CARDS)).min(1),
    density: z.enum(['comfortable', 'compact']),
  })
  .strict()

export const personalizationResetBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    expected_version: z.number().int().min(1),
  })
  .strict()

export type PersonalizationPreferences = z.infer<typeof personalizationPreferencesSchema>
export type PersonalizationSaveBody = z.infer<typeof personalizationSaveBodySchema>
export type PersonalizationResetBody = z.infer<typeof personalizationResetBodySchema>
export type PersonalizationCard = (typeof PERSONALIZATION_CARDS)[number]
