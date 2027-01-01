import { bffRequest } from '@/lib/api/bff-client'

import {
  confirmImportBodySchema,
  importIdSchema,
  importListDataSchema,
  importPreviewSchema,
  importQuerySchema,
  previewImportBodySchema,
  type ConfirmImportBody,
  type ImportPreview,
  type PreviewImportBody,
} from '../schemas/import-sync.schema'

function slugQuery(workspaceSlug: string): string {
  const parsed = importQuerySchema.parse({ workspace_slug: workspaceSlug })
  return `?workspace_slug=${encodeURIComponent(parsed.workspace_slug)}`
}

export async function previewImport(
  body: PreviewImportBody,
  idempotencyKey: string,
): Promise<ImportPreview> {
  const payload = previewImportBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/import-sync/requests', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return importPreviewSchema.parse(data)
}

export async function listImports(workspaceSlug: string) {
  const data = await bffRequest<unknown>(`/bff/import-sync${slugQuery(workspaceSlug)}`, {
    method: 'GET',
    redirectOnUnauthorized: true,
  })
  return importListDataSchema.parse(data)
}

export async function getImportPreview(
  workspaceSlug: string,
  importId: string,
): Promise<ImportPreview> {
  const validId = importIdSchema.parse(importId)
  const data = await bffRequest<unknown>(
    `/bff/import-sync/requests/${encodeURIComponent(validId)}${slugQuery(workspaceSlug)}`,
    { method: 'GET', redirectOnUnauthorized: true },
  )
  return importPreviewSchema.parse(data)
}

export async function getImportDetail(
  workspaceSlug: string,
  importId: string,
): Promise<ImportPreview> {
  const validId = importIdSchema.parse(importId)
  const data = await bffRequest<unknown>(
    `/bff/imports/${encodeURIComponent(validId)}${slugQuery(workspaceSlug)}`,
    { method: 'GET', redirectOnUnauthorized: true },
  )
  return importPreviewSchema.parse(data)
}

export async function confirmImport(
  workspaceSlug: string,
  importId: string,
  body: Omit<ConfirmImportBody, 'workspace_slug'>,
  idempotencyKey: string,
): Promise<ImportPreview> {
  const validId = importIdSchema.parse(importId)
  const payload = confirmImportBodySchema.parse({ workspace_slug: workspaceSlug, ...body })
  const data = await bffRequest<unknown>(
    `/bff/imports/${encodeURIComponent(validId)}/confirm`,
    {
      method: 'POST',
      body: payload,
      headers: { 'Idempotency-Key': idempotencyKey },
      redirectOnUnauthorized: true,
    },
  )
  return importPreviewSchema.parse(data)
}
