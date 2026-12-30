'use client'

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'

import {
  archiveKnowledgeVersion,
  getKnowledgeSource,
  listKnowledgeDocuments,
  listKnowledgeVersions,
  publishKnowledgeRevision,
} from '../api/knowledge.api'
import type { KnowledgeArchiveBody, KnowledgePublishBody } from '../schemas/knowledge.schema'

export const KNOWLEDGE_DOCUMENTS_QUERY_KEY = ['knowledge', 'documents'] as const
export const KNOWLEDGE_SOURCE_QUERY_KEY = ['knowledge', 'source'] as const
export const KNOWLEDGE_VERSIONS_QUERY_KEY = ['knowledge', 'versions'] as const

export function useKnowledgeDocuments(
  workspaceSlug: string | undefined,
  params: { query?: string; limit?: number; offset?: number } = {},
) {
  return useQuery({
    queryKey: [
      ...KNOWLEDGE_DOCUMENTS_QUERY_KEY,
      workspaceSlug ?? '',
      params.query ?? '',
      params.limit ?? 50,
      params.offset ?? 0,
    ] as const,
    queryFn: () =>
      listKnowledgeDocuments({
        workspaceSlug: workspaceSlug as string,
        query: params.query,
        limit: params.limit,
        offset: params.offset,
      }),
    enabled: Boolean(workspaceSlug),
    retry: false,
  })
}

export function useKnowledgeSource(versionId: string | null, workspaceSlug: string | undefined) {
  return useQuery({
    queryKey: [...KNOWLEDGE_SOURCE_QUERY_KEY, versionId ?? '', workspaceSlug ?? ''] as const,
    queryFn: () => getKnowledgeSource(versionId as string, workspaceSlug as string),
    enabled: Boolean(versionId && workspaceSlug),
    retry: false,
  })
}

export function useKnowledgeVersions(
  documentId: string | null,
  workspaceSlug: string | undefined,
) {
  return useQuery({
    queryKey: [...KNOWLEDGE_VERSIONS_QUERY_KEY, documentId ?? '', workspaceSlug ?? ''] as const,
    queryFn: () => listKnowledgeVersions(documentId as string, workspaceSlug as string),
    enabled: Boolean(documentId && workspaceSlug),
    retry: false,
  })
}

export function useArchiveKnowledgeVersion() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { body: KnowledgeArchiveBody; idempotencyKey?: string }) =>
      archiveKnowledgeVersion(input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: KNOWLEDGE_DOCUMENTS_QUERY_KEY })
      await queryClient.invalidateQueries({ queryKey: KNOWLEDGE_VERSIONS_QUERY_KEY })
      toast.success('Versi berhasil diarsipkan.')
    },
  })
}

export function usePublishKnowledgeRevision() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { body: KnowledgePublishBody; idempotencyKey?: string }) =>
      publishKnowledgeRevision(input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: async (result) => {
      await queryClient.invalidateQueries({ queryKey: KNOWLEDGE_DOCUMENTS_QUERY_KEY })
      toast.success(`Revisi v${result.version} "${result.subject}" berhasil diterbitkan.`)
    },
  })
}
