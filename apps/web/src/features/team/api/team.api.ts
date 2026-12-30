import { bffRequest } from '@/lib/api/bff-client'

import {
  teamActivityListDataSchema,
  teamIdSchema,
  teamInvitationDecisionDataSchema,
  teamInvitationListDataSchema,
  teamInviteBodySchema,
  teamInviteDataSchema,
  teamMemberListDataSchema,
  teamMemberRemoveDataSchema,
  teamPermissionUpdateBodySchema,
  teamPermissionsDataSchema,
  teamRemoveMemberBodySchema,
  teamRevokeBodySchema,
  teamRoleUpdateBodySchema,
  teamRoleUpdateDataSchema,
  teamTokenBodySchema,
  type TeamActivityListData,
  type TeamInvitationDecisionData,
  type TeamInvitationListData,
  type TeamInvitationStatus,
  type TeamInviteBody,
  type TeamInviteData,
  type TeamMemberListData,
  type TeamMemberRemoveData,
  type TeamPermissionUpdateBody,
  type TeamPermissionsData,
  type TeamRemoveMemberBody,
  type TeamRevokeBody,
  type TeamRoleUpdateBody,
  type TeamRoleUpdateData,
  type TeamTokenBody,
} from '../schemas/team.schema'

function querySuffix(params?: {
  limit?: number
  offset?: number
  status?: TeamInvitationStatus
}): string {
  if (!params) return ''
  const search = new URLSearchParams()
  if (params.limit !== undefined) search.set('limit', String(params.limit))
  if (params.offset !== undefined) search.set('offset', String(params.offset))
  if (params.status !== undefined) search.set('status', params.status)
  const serialized = search.toString()
  return serialized ? `?${serialized}` : ''
}

export async function inviteTeamMember(
  body: TeamInviteBody,
  idempotencyKey: string,
): Promise<TeamInviteData> {
  const payload = teamInviteBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/team/requests', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return teamInviteDataSchema.parse(data)
}

export async function listTeamInvitations(params?: {
  limit?: number
  offset?: number
  status?: TeamInvitationStatus
}): Promise<TeamInvitationListData> {
  const data = await bffRequest<unknown>(`/bff/team/invitations${querySuffix(params)}`, {
    method: 'GET',
    redirectOnUnauthorized: true,
  })
  return teamInvitationListDataSchema.parse(data)
}

export async function revokeTeamInvitation(
  invitationId: string,
  body: TeamRevokeBody,
  idempotencyKey: string,
): Promise<TeamInvitationDecisionData> {
  const validId = teamIdSchema.parse(invitationId)
  const payload = teamRevokeBodySchema.parse(body)
  const data = await bffRequest<unknown>(
    `/bff/team/invitations/${encodeURIComponent(validId)}/revoke`,
    {
      method: 'POST',
      body: payload,
      headers: { 'Idempotency-Key': idempotencyKey },
      redirectOnUnauthorized: true,
    },
  )
  return teamInvitationDecisionDataSchema.parse(data)
}

export async function acceptTeamInvitation(
  body: TeamTokenBody,
  idempotencyKey: string,
): Promise<TeamInvitationDecisionData> {
  const payload = teamTokenBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/team/invitations/accept', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return teamInvitationDecisionDataSchema.parse(data)
}

export async function rejectTeamInvitation(
  body: TeamTokenBody,
  idempotencyKey: string,
): Promise<TeamInvitationDecisionData> {
  const payload = teamTokenBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/team/invitations/reject', {
    method: 'POST',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return teamInvitationDecisionDataSchema.parse(data)
}

export async function listTeamMembers(params?: {
  limit?: number
  offset?: number
}): Promise<TeamMemberListData> {
  const data = await bffRequest<unknown>(`/bff/team/members${querySuffix(params)}`, {
    method: 'GET',
    redirectOnUnauthorized: true,
  })
  return teamMemberListDataSchema.parse(data)
}

export async function updateTeamMemberRole(
  memberId: string,
  body: TeamRoleUpdateBody,
  idempotencyKey: string,
): Promise<TeamRoleUpdateData> {
  const validId = teamIdSchema.parse(memberId)
  const payload = teamRoleUpdateBodySchema.parse(body)
  const data = await bffRequest<unknown>(`/bff/team/members/${encodeURIComponent(validId)}/role`, {
    method: 'PATCH',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return teamRoleUpdateDataSchema.parse(data)
}

export async function removeTeamMember(
  memberId: string,
  body: TeamRemoveMemberBody,
  idempotencyKey: string,
): Promise<TeamMemberRemoveData> {
  const validId = teamIdSchema.parse(memberId)
  const payload = teamRemoveMemberBodySchema.parse(body)
  const data = await bffRequest<unknown>(
    `/bff/team/members/${encodeURIComponent(validId)}/remove`,
    {
      method: 'POST',
      body: payload,
      headers: { 'Idempotency-Key': idempotencyKey },
      redirectOnUnauthorized: true,
    },
  )
  return teamMemberRemoveDataSchema.parse(data)
}

export async function getTeamPermissions(): Promise<TeamPermissionsData> {
  const data = await bffRequest<unknown>('/bff/team/permissions', {
    method: 'GET',
    redirectOnUnauthorized: true,
  })
  return teamPermissionsDataSchema.parse(data)
}

export async function updateTeamPermission(
  body: TeamPermissionUpdateBody,
  idempotencyKey: string,
): Promise<TeamPermissionsData> {
  const payload = teamPermissionUpdateBodySchema.parse(body)
  const data = await bffRequest<unknown>('/bff/team/permissions', {
    method: 'PATCH',
    body: payload,
    headers: { 'Idempotency-Key': idempotencyKey },
    redirectOnUnauthorized: true,
  })
  return teamPermissionsDataSchema.parse(data)
}

export async function listTeamActivity(params?: {
  limit?: number
  offset?: number
}): Promise<TeamActivityListData> {
  const data = await bffRequest<unknown>(`/bff/team/activity${querySuffix(params)}`, {
    method: 'GET',
    redirectOnUnauthorized: true,
  })
  return teamActivityListDataSchema.parse(data)
}
