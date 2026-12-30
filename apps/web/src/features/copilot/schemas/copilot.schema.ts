import { z } from 'zod'

import { knowledgeWorkspaceSlugSchema } from '@/features/knowledge/schemas/knowledge.schema'

export const copilotAskBodySchema = z
  .object({
    workspace_slug: knowledgeWorkspaceSlugSchema,
    question: z
      .string()
      .trim()
      .min(3, 'Pertanyaan minimal 3 karakter')
      .max(1000, 'Pertanyaan maksimal 1000 karakter'),
    subject: z.string().trim().min(1, 'Subjek wajib diisi').max(150, 'Maksimal 150 karakter'),
  })
  .strict()

export const copilotCitationSchema = z.object({
  document_id: z.uuid(),
  version_id: z.uuid(),
  quote: z.string().min(1),
})

export const copilotAnswerResultSchema = z.object({
  status: z.literal('answered'),
  answer: z.string().min(1),
  limit: z.string().min(1),
  sources: z.array(z.uuid()),
  citations: z.array(copilotCitationSchema),
})

export type CopilotAskBody = z.infer<typeof copilotAskBodySchema>
export type CopilotAnswerResult = z.infer<typeof copilotAnswerResultSchema>
export type CopilotCitation = z.infer<typeof copilotCitationSchema>
