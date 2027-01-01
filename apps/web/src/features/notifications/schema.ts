import { z } from 'zod'

const category = z.enum(['knowledge', 'actions', 'signals'])
export const scope = z.object({ workspace_slug: z.string().min(1).max(100) }).strict()
export const change = z.union([
  scope.extend({ notice_id: z.string().uuid(), version: z.number().int().positive() }),
  scope.extend({ categories: z.array(category).max(3), version: z.number().int().nonnegative() }),
])
export const settings = z
  .object({ version: z.number().int().nonnegative(), categories: z.array(category) })
  .strict()
export const read = z
  .object({ version: z.number().int().positive(), status: z.literal('read') })
  .strict()
export const inboxSchema = settings.extend({
  unread: z.number().int().nonnegative(),
  items: z
    .array(
      z
        .object({
          id: z.string().uuid(),
          category,
          title: z.string(),
          status: z.enum(['unread', 'read']),
          created_at: z.string().datetime({ offset: true }),
          version: z.number().int().positive(),
        })
        .strict(),
    )
    .max(50),
})
export type Change = z.infer<typeof change>
