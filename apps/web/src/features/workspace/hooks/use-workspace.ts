'use client'

import { useMutation, useQuery, useQueryClient, type QueryClient } from '@tanstack/react-query'
import { useRouter } from 'next/navigation'
import { useRef } from 'react'
import { toast } from 'sonner'

import {
  archiveCurrentWorkspace,
  createBranch,
  createWorkspace,
  getBusinessProfile,
  getCurrentWorkspace,
  getIsolationStatus,
  listMembers,
  listWorkspaces,
  provisionBusiness,
  runIsolationAudit,
  saveBusinessProfile,
  selectWorkspace,
  switchWorkspace,
  transferOwnership,
  updateBranch,
  updateCurrentWorkspace,
} from '../api/workspace.api'
import type {
  BusinessProfileUpdateBody,
  BusinessProvisionBody,
  IsolationAuditBody,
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
export const BUSINESS_PROFILE_QUERY_KEY = ['business', 'profile'] as const
export const ISOLATION_STATUS_QUERY_KEY = ['business', 'isolation'] as const

export async function clearTenantCache(queryClient: QueryClient): Promise<void> {
  await queryClient.cancelQueries()
  queryClient.clear()
}

export function useIdempotencyKeyStore() {
  const keysRef = useRef<Map<string, string>>(new Map())

  const getKey = (signature: string): string => {
    const existing = keysRef.current.get(signature)
    if (existing) return existing
    const next = crypto.randomUUID()
    keysRef.current.set(signature, next)
    return next
  }

  const clearKey = (signature: string): void => {
    keysRef.current.delete(signature)
  }

  return { getKey, clearKey }
}

export function useCurrentWorkspace() {
  return useQuery({
    queryKey: WORKSPACE_QUERY_KEY,
    queryFn: getCurrentWorkspace,
    retry: false,
  })
}

export function useBusinessProfile() {
  return useQuery({
    queryKey: BUSINESS_PROFILE_QUERY_KEY,
    queryFn: getBusinessProfile,
    retry: false,
  })
}

export function useIsolationStatus() {
  return useQuery({
    queryKey: ISOLATION_STATUS_QUERY_KEY,
    queryFn: getIsolationStatus,
    retry: false,
  })
}

export function useProvisionBusiness() {
  const queryClient = useQueryClient()
  const router = useRouter()
  return useMutation({
    mutationFn: (input: { body: BusinessProvisionBody; idempotencyKey?: string }) =>
      provisionBusiness(input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: async () => {
      await clearTenantCache(queryClient)
      toast.success('Bisnis tunggal berhasil diverifikasi.')
      router.refresh()
    },
  })
}

export function useSaveBusinessProfile() {
  const queryClient = useQueryClient()
  const router = useRouter()
  return useMutation({
    mutationFn: (input: { body: BusinessProfileUpdateBody; idempotencyKey: string }) =>
      saveBusinessProfile(input.body, input.idempotencyKey),
    onSuccess: async (profile) => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: BUSINESS_PROFILE_QUERY_KEY }),
        queryClient.invalidateQueries({ queryKey: WORKSPACE_QUERY_KEY }),
        queryClient.invalidateQueries({ queryKey: ISOLATION_STATUS_QUERY_KEY }),
      ])
      toast.success(`Profil bisnis ${profile.business_name} berhasil disimpan.`)
      router.refresh()
    },
  })
}

export function useRunIsolationAudit() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { body: IsolationAuditBody; idempotencyKey?: string }) =>
      runIsolationAudit(input.body, input.idempotencyKey ?? crypto.randomUUID()),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ISOLATION_STATUS_QUERY_KEY }),
        queryClient.invalidateQueries({ queryKey: BUSINESS_PROFILE_QUERY_KEY }),
        queryClient.invalidateQueries({ queryKey: WORKSPACE_QUERY_KEY }),
      ])
      toast.success('Verifikasi isolasi dan kepemilikan selesai.')
    },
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
      await clearTenantCache(queryClient)
      toast.success(`Bisnis aktif beralih ke ${result.workspace.name}.`)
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
      await clearTenantCache(queryClient)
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
      await clearTenantCache(queryClient)
      toast.success(`Bisnis ${workspace.name} berhasil dibuat.`)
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
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: WORKSPACE_QUERY_KEY }),
        queryClient.invalidateQueries({ queryKey: BUSINESS_PROFILE_QUERY_KEY }),
      ])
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
      await queryClient.invalidateQueries({ queryKey: WORKSPACE_QUERY_KEY })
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
      await queryClient.invalidateQueries({ queryKey: WORKSPACE_QUERY_KEY })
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
      await clearTenantCache(queryClient)
      toast.success('Kepemilikan bisnis berhasil dipindahkan.')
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
      await clearTenantCache(queryClient)
      toast.success('Bisnis berhasil diarsipkan.')
      router.replace('/login')
      router.refresh()
    },
  })
}
