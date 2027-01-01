'use client'

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'

import {
  connectIntegration,
  disconnectIntegration,
  listIntegrationConnections,
  listIntegrationProviders,
} from '../api/integrations.api'
import { formatIntegrationError } from '../lib/integrations-format'
import type { ConnectIntegrationBody } from '../schemas/integrations.schema'

export const INTEGRATION_PROVIDERS_QUERY_KEY = ['integrations', 'providers'] as const
export const INTEGRATION_CONNECTIONS_QUERY_KEY = ['integrations', 'connections'] as const

export function useIntegrationProviders(enabled = true) {
  return useQuery({
    queryKey: INTEGRATION_PROVIDERS_QUERY_KEY,
    queryFn: () => listIntegrationProviders(),
    enabled,
    retry: false,
  })
}

export function useIntegrationConnections(workspaceSlug: string | undefined, enabled = true) {
  return useQuery({
    queryKey: [...INTEGRATION_CONNECTIONS_QUERY_KEY, workspaceSlug ?? ''] as const,
    queryFn: () => listIntegrationConnections(workspaceSlug as string),
    enabled: enabled && Boolean(workspaceSlug),
    retry: false,
  })
}

export function useConnectIntegration(workspaceSlug: string | undefined) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      body,
      idempotencyKey,
    }: {
      body: Omit<ConnectIntegrationBody, 'workspace_slug'>
      idempotencyKey: string
    }) =>
      connectIntegration({ ...body, workspace_slug: workspaceSlug as string }, idempotencyKey),
    onSuccess: async (result) => {
      await queryClient.invalidateQueries({ queryKey: INTEGRATION_CONNECTIONS_QUERY_KEY })
      if (result.status === 'pending') {
        toast.warning('Koneksi tertunda: penyedia meminta izin tulis.')
      } else {
        toast.success('Koneksi berhasil diizinkan.')
      }
    },
    onError: (error) => {
      toast.error(formatIntegrationError(error))
    },
  })
}

export function useDisconnectIntegration(workspaceSlug: string | undefined) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      integrationId,
      expectedVersion,
      idempotencyKey,
    }: {
      integrationId: string
      expectedVersion: number
      idempotencyKey: string
    }) =>
      disconnectIntegration(
        workspaceSlug as string,
        integrationId,
        { expected_version: expectedVersion },
        idempotencyKey,
      ),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: INTEGRATION_CONNECTIONS_QUERY_KEY })
      toast.success('Koneksi diputus dan kredensial dicabut.')
    },
    onError: (error) => {
      toast.error(formatIntegrationError(error))
    },
  })
}
