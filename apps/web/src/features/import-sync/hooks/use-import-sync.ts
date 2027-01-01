'use client'

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'

import {
  confirmImport,
  getImportPreview,
  listImports,
  previewImport,
} from '../api/import-sync.api'
import { formatImportError, previewSummary } from '../lib/import-sync-format'
import type { PreviewImportBody } from '../schemas/import-sync.schema'

export const IMPORT_LIST_QUERY_KEY = ['import-sync', 'imports'] as const
export const importPreviewQueryKey = (importId: string) =>
  ['import-sync', 'preview', importId] as const

export function useImportList(workspaceSlug: string | undefined, enabled = true) {
  return useQuery({
    queryKey: [...IMPORT_LIST_QUERY_KEY, workspaceSlug ?? ''] as const,
    queryFn: () => listImports(workspaceSlug as string),
    enabled: enabled && Boolean(workspaceSlug),
    retry: false,
  })
}

export function useImportPreview(
  workspaceSlug: string | undefined,
  importId: string | undefined,
  enabled = true,
) {
  return useQuery({
    queryKey: importPreviewQueryKey(importId ?? ''),
    queryFn: () => getImportPreview(workspaceSlug as string, importId as string),
    enabled: enabled && Boolean(workspaceSlug) && Boolean(importId),
    retry: false,
  })
}

export function usePreviewImport(workspaceSlug: string | undefined) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      body,
      idempotencyKey,
    }: {
      body: Omit<PreviewImportBody, 'workspace_slug'>
      idempotencyKey: string
    }) =>
      previewImport({ ...body, workspace_slug: workspaceSlug as string }, idempotencyKey),
    onSuccess: async (preview) => {
      await queryClient.invalidateQueries({ queryKey: IMPORT_LIST_QUERY_KEY })
      await queryClient.invalidateQueries({ queryKey: importPreviewQueryKey(preview.import_id) })
      if (preview.status === 'uploaded') {
        toast.warning('Pratinjau ditahan: kolom SKU hilang.')
      } else {
        toast.success(previewSummary(preview))
      }
    },
    onError: (error) => {
      toast.error(formatImportError(error))
    },
  })
}

export function useConfirmImport(workspaceSlug: string | undefined) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      importId,
      expectedVersion,
      idempotencyKey,
    }: {
      importId: string
      expectedVersion: number
      idempotencyKey: string
    }) =>
      confirmImport(
        workspaceSlug as string,
        importId,
        { expected_version: expectedVersion },
        idempotencyKey,
      ),
    onSuccess: async (preview) => {
      await queryClient.invalidateQueries({ queryKey: IMPORT_LIST_QUERY_KEY })
      await queryClient.invalidateQueries({ queryKey: importPreviewQueryKey(preview.import_id) })
      toast.success(previewSummary(preview))
    },
    onError: (error) => {
      toast.error(formatImportError(error))
    },
  })
}
