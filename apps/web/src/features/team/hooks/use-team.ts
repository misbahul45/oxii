import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { toast } from 'sonner'

import { WORKSPACE_QUERY_KEY } from '@/features/workspace/hooks/use-workspace'
import { createIdempotencyKeyStore } from '@/lib/api/idempotency'

import {
  acceptTeamInvitation,
  getTeamPermissions,
  inviteTeamMember,
  listTeamActivity,
  listTeamInvitations,
  listTeamMembers,
  rejectTeamInvitation,
  removeTeamMember,
  revokeTeamInvitation,
  updateTeamMemberRole,
  updateTeamPermission,
} from '../api/team.api'
import { formatRoleLabel } from '../lib/team-format'
import type {
  TeamInvitationStatus,
  TeamInviteBody,
  TeamPermissionUpdateBody,
  TeamRemoveMemberBody,
  TeamRevokeBody,
  TeamRoleUpdateBody,
  TeamTokenBody,
} from '../schemas/team.schema'

export const TEAM_MEMBERS_QUERY_KEY = ['team', 'members'] as const
export const TEAM_INVITATIONS_QUERY_KEY = ['team', 'invitations'] as const
export const TEAM_PERMISSIONS_QUERY_KEY = ['team', 'permissions'] as const
export const TEAM_ACTIVITY_QUERY_KEY = ['team', 'activity'] as const

async function invalidateTeamContext(queryClient: ReturnType<typeof useQueryClient>) {
  await Promise.all([
    queryClient.invalidateQueries({ queryKey: TEAM_MEMBERS_QUERY_KEY }),
    queryClient.invalidateQueries({ queryKey: TEAM_INVITATIONS_QUERY_KEY }),
    queryClient.invalidateQueries({ queryKey: TEAM_PERMISSIONS_QUERY_KEY }),
    queryClient.invalidateQueries({ queryKey: TEAM_ACTIVITY_QUERY_KEY }),
    queryClient.invalidateQueries({ queryKey: WORKSPACE_QUERY_KEY }),
  ])
}

export function useTeamMembers(params?: { limit?: number; offset?: number }, enabled = true) {
  return useQuery({
    queryKey: [...TEAM_MEMBERS_QUERY_KEY, params?.limit ?? 20, params?.offset ?? 0] as const,
    queryFn: () => listTeamMembers(params),
    enabled,
    retry: false,
  })
}

export function useTeamInvitations(
  params?: { limit?: number; offset?: number; status?: TeamInvitationStatus },
  enabled = true,
) {
  return useQuery({
    queryKey: [
      ...TEAM_INVITATIONS_QUERY_KEY,
      params?.status ?? 'all',
      params?.limit ?? 20,
      params?.offset ?? 0,
    ] as const,
    queryFn: () => listTeamInvitations(params),
    enabled,
    retry: false,
  })
}

export function useTeamPermissions(enabled = true) {
  return useQuery({
    queryKey: TEAM_PERMISSIONS_QUERY_KEY,
    queryFn: () => getTeamPermissions(),
    enabled,
    retry: false,
  })
}

export function useTeamActivity(params?: { limit?: number; offset?: number }, enabled = true) {
  return useQuery({
    queryKey: [...TEAM_ACTIVITY_QUERY_KEY, params?.limit ?? 20, params?.offset ?? 0] as const,
    queryFn: () => listTeamActivity(params),
    enabled,
    retry: false,
  })
}

export function useInviteTeamMember() {
  const queryClient = useQueryClient()
  const [keyStore] = useState(() => createIdempotencyKeyStore())
  return useMutation({
    mutationFn: (input: { body: TeamInviteBody; idempotencyKey?: string }) =>
      inviteTeamMember(
        input.body,
        input.idempotencyKey ?? keyStore.keyFor(JSON.stringify(['invite', input.body])),
      ),
    onSuccess: async (result) => {
      keyStore.clear()
      await invalidateTeamContext(queryClient)
      if (result.invite_token) {
        toast.success(`Invitation created for ${result.invitation.email}.`)
        return
      }
      toast.success(`Invitation saved as pending for ${result.invitation.email}.`)
    },
  })
}

export function useRevokeTeamInvitation() {
  const queryClient = useQueryClient()
  const [keyStore] = useState(() => createIdempotencyKeyStore())
  return useMutation({
    mutationFn: (input: { invitationId: string; body: TeamRevokeBody; idempotencyKey?: string }) =>
      revokeTeamInvitation(
        input.invitationId,
        input.body,
        input.idempotencyKey ??
          keyStore.keyFor(JSON.stringify(['revoke', input.invitationId, input.body])),
      ),
    onSuccess: async (result) => {
      keyStore.clear()
      await invalidateTeamContext(queryClient)
      toast.success(`Invitation for ${result.invitation.email} revoked.`)
    },
  })
}

export function useAcceptTeamInvitation() {
  const queryClient = useQueryClient()
  const [keyStore] = useState(() => createIdempotencyKeyStore())
  return useMutation({
    mutationFn: (input: { body: TeamTokenBody; idempotencyKey?: string }) =>
      acceptTeamInvitation(
        input.body,
        input.idempotencyKey ?? keyStore.keyFor(JSON.stringify(['accept', input.body])),
      ),
    onSuccess: async () => {
      keyStore.clear()
      await invalidateTeamContext(queryClient)
      toast.success('Team invitation accepted.')
    },
  })
}

export function useRejectTeamInvitation() {
  const queryClient = useQueryClient()
  const [keyStore] = useState(() => createIdempotencyKeyStore())
  return useMutation({
    mutationFn: (input: { body: TeamTokenBody; idempotencyKey?: string }) =>
      rejectTeamInvitation(
        input.body,
        input.idempotencyKey ?? keyStore.keyFor(JSON.stringify(['reject', input.body])),
      ),
    onSuccess: async () => {
      keyStore.clear()
      await invalidateTeamContext(queryClient)
      toast.success('Team invitation declined.')
    },
  })
}

export function useUpdateTeamMemberRole() {
  const queryClient = useQueryClient()
  const [keyStore] = useState(() => createIdempotencyKeyStore())
  return useMutation({
    mutationFn: (input: { memberId: string; body: TeamRoleUpdateBody; idempotencyKey?: string }) =>
      updateTeamMemberRole(
        input.memberId,
        input.body,
        input.idempotencyKey ??
          keyStore.keyFor(JSON.stringify(['role', input.memberId, input.body])),
      ),
    onSuccess: async (result) => {
      keyStore.clear()
      await invalidateTeamContext(queryClient)
      toast.success(`Member role updated to ${formatRoleLabel(result.role)}.`)
    },
  })
}

export function useRemoveTeamMember() {
  const queryClient = useQueryClient()
  const [keyStore] = useState(() => createIdempotencyKeyStore())
  return useMutation({
    mutationFn: (input: {
      memberId: string
      body: TeamRemoveMemberBody
      idempotencyKey?: string
    }) =>
      removeTeamMember(
        input.memberId,
        input.body,
        input.idempotencyKey ??
          keyStore.keyFor(JSON.stringify(['remove', input.memberId, input.body])),
      ),
    onSuccess: async (result) => {
      keyStore.clear()
      await invalidateTeamContext(queryClient)
      const reassignedText =
        result.reassigned_jobs_count > 0
          ? ` ${result.reassigned_jobs_count} active job${result.reassigned_jobs_count === 1 ? '' : 's'} reassigned.`
          : ''
      toast.success(`Member removed.${reassignedText}`)
    },
  })
}

export function useUpdateTeamPermission() {
  const queryClient = useQueryClient()
  const [keyStore] = useState(() => createIdempotencyKeyStore())
  return useMutation({
    mutationFn: (input: { body: TeamPermissionUpdateBody; idempotencyKey?: string }) =>
      updateTeamPermission(
        input.body,
        input.idempotencyKey ?? keyStore.keyFor(JSON.stringify(['permission', input.body])),
      ),
    onSuccess: async () => {
      keyStore.clear()
      await invalidateTeamContext(queryClient)
      toast.success('Role permission override updated.')
    },
  })
}
