'use client'

import { useMutation, useQuery, useQueryClient, type QueryClient } from '@tanstack/react-query'
import { useRouter } from 'next/navigation'
import { toast } from 'sonner'

import {
  archiveCurrentWorkspace,
  createBranch,
  createWorkspace,
  getCurrentWorkspace,
  listMembers,
  listWorkspaces,
  selectWorkspace,
  switchWorkspace,
  transferOwnership,
  updateBranch,
  updateCurrentWorkspace,
} from '../api/workspace.api'
import type {
  OwnershipTransferBody,
  WorkspaceArchiveBody,
  WorkspaceBranchBody,
  WorkspaceBranchUpdateBody,
  WorkspaceCreateBody,
  WorkspaceSelectBody,
  WorkspaceSwitchBody,
  WorkspaceUpdateBody,
} from '../schemas/workspace.schema'

export const WORKSPACE_QUERY_KEY = ['workspace'] as const
export const WORKSPACES_QUERY_KEY = ['workspaces'] as const
export const WORKSPACE_MEMBERS_QUERY_KEY = ['workspace', 'members'] as const

async function invalidateWorkspaceContext(queryClient: QueryClient): Promise<void> {
  await Promise.all([
    queryClient.invalidateQueries({ queryKey: ['session'] }),
    queryClient.invalidateQueries({ queryKey: ['auth-session-user'] }),
    queryClient.invalidateQueries({ queryKey: ['auth-sessions'] }),
    queryClient.invalidateQueries({ queryKey: WORKSPACE_QUERY_KEY }),
    queryClient.invalidateQueries({ queryKey: WORKSPACES_QUERY_KEY }),
    queryClient.invalidateQueries({ queryKey: ['jobs-list'] }),
    queryClient.invalidateQueries({ queryKey: ['job-detail'] }),
    queryClient.invalidateQueries({ queryKey: ['job-events'] }),
    queryClient.invalidateQueries({ queryKey: ['job-summary'] }),
    queryClient.invalidateQueries({ queryKey: ['dashboard-jobs'] }),
    queryClient.invalidateQueries({ queryKey: ['dashboard-summary'] }),
    queryClient.invalidateQueries({ queryKey: ['orchestrator-execution'] }),
    queryClient.invalidateQueries({ queryKey: ['orchestrator-summary'] }),
    queryClient.invalidateQueries({ queryKey: ['copilot-job'] }),
  ])
}

export function useCurrentWorkspace() {
  return useQuery({
    queryKey: WORKSPACE_QUERY_KEY,
    queryFn: getCurrentWorkspace,
    retry: false,
  })
}

export function useWorkspaces(params?: { limit?: number; offset?: number }) {
  return useQuery({
    queryKey: [...WORKSPACES_QUERY_KEY, params?.limit ?? 20, params?.offset ?? 0] as const,
    queryFn: () => listWorkspaces(params),
    retry: false,
  })
}

export function useWorkspaceMembers(
  enabled: boolean,
  params?: { limit?: number; offset?: number },
) {
  return useQuery({
    queryKey: [...WORKSPACE_MEMBERS_QUERY_KEY, params?.limit ?? 20, params?.offset ?? 0] as const,
    queryFn: () => listMembers(params),
    enabled,
    retry: false,
  })
}

export function useSelectWorkspace() {
  const queryClient = useQueryClient()
  const router = useRouter()
  return useMutation({
    mutationFn: (input: { body: WorkspaceSelectBody; idempotencyKey?: string }) =>
      selectWorkspace(input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: async (result) => {
      await invalidateWorkspaceContext(queryClient)
      toast.success(`Ruang kerja aktif beralih ke ${result.workspace.name}.`)
      router.refresh()
    },
  })
}

export function useSwitchWorkspace() {
  const queryClient = useQueryClient()
  const router = useRouter()
  return useMutation({
    mutationFn: (input: {
      workspaceId: string
      body?: WorkspaceSwitchBody
      idempotencyKey?: string
    }) =>
      switchWorkspace(
        input.workspaceId,
        input.body ?? {},
        input.idempotencyKey ?? crypto.randomUUID(),
      ),
    onSuccess: async (result) => {
      await invalidateWorkspaceContext(queryClient)
      toast.success(`Berhasil beralih ke ${result.workspace.name}.`)
      router.refresh()
    },
  })
}

export function useCreateWorkspace() {
  const queryClient = useQueryClient()
  const router = useRouter()
  return useMutation({
    mutationFn: (input: { body: WorkspaceCreateBody; idempotencyKey?: string }) =>
      createWorkspace(input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: async (workspace) => {
      await invalidateWorkspaceContext(queryClient)
      toast.success(`Ruang kerja ${workspace.name} berhasil dibuat.`)
      router.refresh()
    },
  })
}

export function useUpdateCurrentWorkspace() {
  const queryClient = useQueryClient()
  const router = useRouter()
  return useMutation({
    mutationFn: (input: { body: WorkspaceUpdateBody; idempotencyKey?: string }) =>
      updateCurrentWorkspace(input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: async (workspace) => {
      await invalidateWorkspaceContext(queryClient)
      toast.success(`Pengaturan ${workspace.name} berhasil disimpan.`)
      router.refresh()
    },
  })
}

export function useCreateBranch() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { body: WorkspaceBranchBody; idempotencyKey?: string }) =>
      createBranch(input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: async (branch) => {
      await invalidateWorkspaceContext(queryClient)
      toast.success(`Cabang ${branch.name} berhasil ditambahkan.`)
    },
  })
}

export function useUpdateBranch() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: {
      branchId: string
      body: WorkspaceBranchUpdateBody
      idempotencyKey?: string
    }) => updateBranch(input.branchId, input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: async (branch) => {
      await invalidateWorkspaceContext(queryClient)
      toast.success(`Cabang ${branch.name} berhasil diperbarui.`)
    },
  })
}

export function useTransferOwnership() {
  const queryClient = useQueryClient()
  const router = useRouter()
  return useMutation({
    mutationFn: (input: { body: OwnershipTransferBody; idempotencyKey?: string }) =>
      transferOwnership(input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: async () => {
      await invalidateWorkspaceContext(queryClient)
      toast.success('Kepemilikan ruang kerja berhasil dipindahkan.')
      router.refresh()
    },
  })
}

export function useArchiveCurrentWorkspace() {
  const queryClient = useQueryClient()
  const router = useRouter()
  return useMutation({
    mutationFn: (input: { body: WorkspaceArchiveBody; idempotencyKey?: string }) =>
      archiveCurrentWorkspace(input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: async () => {
      queryClient.clear()
      toast.success('Ruang kerja berhasil diarsipkan.')
      router.replace('/login')
      router.refresh()
    },
  })
}
