import { z } from 'zod'

export const notificationCategorySchema = z.enum([
  'approval_requests',
  'policy_changes',
  'security_alerts',
  'system_updates',
])
export const notificationChannelSchema = z.enum(['in_app', 'email'])
export const notificationPrioritySchema = z.enum(['low', 'normal', 'high', 'critical'])
export const notificationStatusSchema = z.enum(['unread', 'read'])

export const notificationsListQuerySchema = z.object({
  status: z.enum(['all', 'unread', 'read']).optional(),
  category: notificationCategorySchema.optional(),
  limit: z.coerce.number().int().min(1).max(100).default(20),
  offset: z.coerce.number().int().min(0).default(0),
})

export const markNotificationReadSchema = z
  .object({
    notification_id: z.string().uuid('ID notifikasi tidak valid'),
    expected_version: z.coerce.number().int().min(1),
  })
  .strict()

export const notificationPreferenceInputSchema = z
  .object({
    category: notificationCategorySchema,
    channel: notificationChannelSchema,
    enabled: z.boolean(),
  })
  .strict()

export const updateNotificationPreferencesSchema = z
  .object({
    preferences: z.array(notificationPreferenceInputSchema).min(1).max(20),
    expected_version: z.coerce.number().int().min(1).optional(),
  })
  .strict()

export const notificationItemSchema = z.object({
  id: z.string().uuid(),
  tenant_id: z.string().uuid(),
  user_id: z.string().uuid(),
  category: notificationCategorySchema,
  channel: notificationChannelSchema,
  priority: notificationPrioritySchema,
  title: z.string(),
  body: z.string(),
  action_url: z.string().nullable(),
  status: notificationStatusSchema,
  read_at: z.string().nullable(),
  version: z.number().int().min(1),
  created_at: z.string(),
})

export const notificationListDataSchema = z.object({
  tenant_id: z.string().uuid(),
  items: z.array(notificationItemSchema),
  total: z.number().int().min(0),
  unread_count: z.number().int().min(0),
  limit: z.number().int().min(1),
  offset: z.number().int().min(0),
})

export const notificationReadDataSchema = z.object({
  notification: notificationItemSchema,
  unread_count: z.number().int().min(0),
  status: notificationStatusSchema,
  event_name: z.string(),
  correlation_id: z.string(),
  changed: z.boolean(),
  replayed: z.boolean().default(false),
})

export const notificationPreferenceItemSchema = z.object({
  category: notificationCategorySchema,
  channel: notificationChannelSchema,
  enabled: z.boolean(),
  version: z.number().int().min(1),
  updated_at: z.string().nullable(),
})

export const notificationPreferencesDataSchema = z.object({
  tenant_id: z.string().uuid(),
  user_id: z.string().uuid(),
  version: z.number().int().min(1),
  items: z.array(notificationPreferenceItemSchema),
  available_channels: z.array(notificationChannelSchema),
  event_name: z.string().nullable().optional(),
  correlation_id: z.string().nullable().optional(),
  replayed: z.boolean().default(false),
})

export const notificationLookupDataSchema = z.object({
  found: z.boolean(),
  notification: notificationItemSchema.nullable(),
})

export type NotificationCategory = z.infer<typeof notificationCategorySchema>
export type NotificationChannel = z.infer<typeof notificationChannelSchema>
export type NotificationItem = z.infer<typeof notificationItemSchema>
export type NotificationListData = z.infer<typeof notificationListDataSchema>
export type NotificationReadData = z.infer<typeof notificationReadDataSchema>
export type NotificationPreferenceItem = z.infer<typeof notificationPreferenceItemSchema>
export type NotificationPreferencesData = z.infer<typeof notificationPreferencesDataSchema>
export type MarkNotificationReadInput = z.infer<typeof markNotificationReadSchema>
export type UpdateNotificationPreferencesInput = z.infer<typeof updateNotificationPreferencesSchema>
