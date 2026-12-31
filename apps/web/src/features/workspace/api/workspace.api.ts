import { bffRequest } from '@/lib/api/bff-client'

import {
  businessProfileSchema,
  businessProfileUpdateBodySchema,
  businessProvisionBodySchema,
  businessProvisionResultSchema,
  isolationAuditBodySchema,
  isolationStatusSchema,
  ownershipTransferBodySchema,
  ownershipTransferDataSchema,
  workspaceArchiveBodySchema,
  workspaceArchiveDataSchema,
  workspaceBranchBodySchema,
  workspaceBranchSummarySchema,
  workspaceBranchUpdateBodySchema,
  workspaceCreateBodySchema,
  workspaceDetailSchema,
  workspaceIdSchema,
  workspaceListDataSchema,
  workspaceMemberListDataSchema,
  workspaceSelectBodySchema,
  workspaceSelectionResultSchema,
  workspaceSwitchBodySchema,
  workspaceUpdateBodySchema,
  type BusinessProfile,
  type BusinessProfileUpdateBody,
  type BusinessProvisionBody,
  type BusinessProvisionResult,
  type IsolationAuditBody,
  type IsolationStatus,
  type OwnershipTransferBody,
  type OwnershipTransferData,
  type WorkspaceArchiveBody,
  type WorkspaceArchiveData,
  type WorkspaceBranchBody,
  type WorkspaceBranchSummary,
  type WorkspaceBranchUpdateBody,
  type WorkspaceCreateBody,
  type WorkspaceDetail,
  type WorkspaceListData,
  type WorkspaceMemberListData,
  type WorkspaceSelectBody,
  type WorkspaceSelectionResult,
  type WorkspaceSwitchBody,
  type WorkspaceUpdateBody,
} from '../schemas/workspace.schema'

function stripToken(value: unknown): unknown {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) return value
  const sanitized: Record<string, unknown> = {}
  for (const [key, entry] of Object.entries(value)) {
    if (key !== 'token') sanitized[key] = entry
  }
  return sanitized
}

function querySuffix(params?: { limit?: number; offset?: number }): string {
  if (!params) return ''
  const search = new URLSearchParams()
  if (params.limit !== undefined) search.set('limit', String(params.limit))
  if (params.offset !== undefined) search.set('offset', String(params.offset))
  const serialized = search.toString()
  return serialized ? `?${serialized}` : ''
}

export async function listWorkspaces(params?: {
  limit?: number
  offset?: number
}): Promise<WorkspaceListData> {
  const data = await bffRequest<unknown>(`/bff/workspaces${querySuffix(params)}`, {
    method: 'GET',
    redirectOnUnauthorized: true,
  })
  return workspaceListDataSchema.parse(data)
}

export async function getCurrentWorkspace(): Promise<WorkspaceDetail> {
  const data = await bffRequest<unknown>('/bff/workspaces/current', {
    method: 'GET',
    redirectOnUnauthorized: true,
  })
  return workspaceDetailSchema.parse(data)
}

export async function selectWorkspace(
  body: WorkspaceSelectBody,
  idempotencyKey: string,
): Promise<WorkspaceSelectionResult> {
  const payload = workspaceSelectBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/workspace/requests', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return workspaceSelectionResultSchema.parse(stripToken(data))
}

export async function switchWorkspace(
  workspaceId: string,
  body: WorkspaceSwitchBody,
  idempotencyKey: string,
): Promise<WorkspaceSelectionResult> {
  const validId = workspaceIdSchema.parse(workspaceId)
  const payload = workspaceSwitchBodySchema.parse(body)
  const data = await bffRequest<unknown>(`/bff/workspaces/${encodeURIComponent(validId)}/switch`, {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return workspaceSelectionResultSchema.parse(stripToken(data))
}

export async function createWorkspace(
  body: WorkspaceCreateBody,
  idempotencyKey: string,
): Promise<WorkspaceDetail> {
  const payload = workspaceCreateBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/workspaces', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return workspaceDetailSchema.parse(data)
}

export async function updateCurrentWorkspace(
  body: WorkspaceUpdateBody,
  idempotencyKey: string,
): Promise<WorkspaceDetail> {
  const payload = workspaceUpdateBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/workspaces/current', {
    method: 'PATCH',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return workspaceDetailSchema.parse(data)
}

export async function createBranch(
  body: WorkspaceBranchBody,
  idempotencyKey: string,
): Promise<WorkspaceBranchSummary> {
  const payload = workspaceBranchBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/workspaces/current/branches', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return workspaceBranchSummarySchema.parse(data)
}

export async function updateBranch(
  branchId: string,
  body: WorkspaceBranchUpdateBody,
  idempotencyKey: string,
): Promise<WorkspaceBranchSummary> {
  const validId = workspaceIdSchema.parse(branchId)
  const payload = workspaceBranchUpdateBodySchema.parse(body)
  const data = await bffRequest<unknown>(
    `/bff/workspaces/current/branches/${encodeURIComponent(validId)}`,
    {
      method: 'PATCH',
      body: payload,
      headers: { 'Idempotency-Key': idempotencyKey },
      redirectOnUnauthorized: true,
    },
  )
  return workspaceBranchSummarySchema.parse(data)
}

export async function listMembers(params?: {
  limit?: number
  offset?: number
}): Promise<WorkspaceMemberListData> {
  const data = await bffRequest<unknown>(`/bff/workspaces/current/members${querySuffix(params)}`, {
    method: 'GET',
    redirectOnUnauthorized: true,
  })
  return workspaceMemberListDataSchema.parse(data)
}

export async function transferOwnership(
  body: OwnershipTransferBody,
  idempotencyKey: string,
): Promise<OwnershipTransferData> {
  const payload = ownershipTransferBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/workspaces/current/ownership/transfer', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return ownershipTransferDataSchema.parse(data)
}

export async function archiveCurrentWorkspace(
  body: WorkspaceArchiveBody,
  idempotencyKey: string,
): Promise<WorkspaceArchiveData> {
  const payload = workspaceArchiveBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/workspaces/current/archive', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return workspaceArchiveDataSchema.parse(data)
}

export async function getBusinessProfile(): Promise<BusinessProfile> {
  const data = await bffRequest<unknown>('/bff/profile', {
    method: 'GET',
    redirectOnUnauthorized: true,
  })
  return businessProfileSchema.parse(data)
}

export async function provisionBusiness(
  body: BusinessProvisionBody,
  idempotencyKey: string,
): Promise<BusinessProvisionResult> {
  const payload = businessProvisionBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/business', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return businessProvisionResultSchema.parse(data)
}

export async function saveBusinessProfile(
  body: BusinessProfileUpdateBody,
  idempotencyKey: string,
): Promise<BusinessProfile> {
  const payload = businessProfileUpdateBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/profile', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return businessProfileSchema.parse(data)
}

export async function getIsolationStatus(): Promise<IsolationStatus> {
  const data = await bffRequest<unknown>('/bff/isolation', {
    method: 'GET',
    redirectOnUnauthorized: true,
  })
  return isolationStatusSchema.parse(data)
}

export async function runIsolationAudit(
  body: IsolationAuditBody,
  idempotencyKey: string,
): Promise<IsolationStatus> {
  const payload = isolationAuditBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/isolation', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return isolationStatusSchema.parse(data)
}
