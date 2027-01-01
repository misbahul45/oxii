'use client'

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import {
  fetchNotificationPreferences,
  fetchNotifications,
  markNotificationRead,
  updateNotificationPreferences,
} from '../api/notifications.api'
import type {
  MarkNotificationReadInput,
  NotificationCategory,
  UpdateNotificationPreferencesInput,
} from '../schemas/notifications.schema'

export const NOTIFICATIONS_QUERY_KEY = ['notifications'] as const
export const NOTIFICATION_PREFS_QUERY_KEY = ['notification-preferences'] as const

export function useNotificationsList(params: {
  status?: 'all' | 'unread' | 'read'
  category?: NotificationCategory
  limit?: number
  offset?: number
}) {
  return useQuery({
    queryKey: [
      ...NOTIFICATIONS_QUERY_KEY,
      params.status ?? 'all',
      params.category ?? 'all',
      params.limit ?? 20,
      params.offset ?? 0,
    ],
    queryFn: () => fetchNotifications(params),
    retry: false,
  })
}

export function useMarkNotificationReadMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      input,
      idempotencyKey,
    }: {
      input: MarkNotificationReadInput
      idempotencyKey: string
    }) => markNotificationRead(input, idempotencyKey),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: NOTIFICATIONS_QUERY_KEY })
    },
  })
}

export function useNotificationPreferences() {
  return useQuery({
    queryKey: NOTIFICATION_PREFS_QUERY_KEY,
    queryFn: fetchNotificationPreferences,
    retry: false,
  })
}

export function useUpdateNotificationPreferencesMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      input,
      idempotencyKey,
    }: {
      input: UpdateNotificationPreferencesInput
      idempotencyKey: string
    }) => updateNotificationPreferences(input, idempotencyKey),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: NOTIFICATION_PREFS_QUERY_KEY })
    },
  })
}
