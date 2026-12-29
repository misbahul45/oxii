'use client'

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useRouter } from 'next/navigation'
import { toast } from 'sonner'

import { deactivateAccount, listSessions, revokeSession } from '../api/account-security.api'

export const SESSIONS_QUERY_KEY = ['auth-sessions'] as const

export function useDeactivateAccount() {
  const router = useRouter()
  return useMutation({
    mutationFn: (idempotencyKey: string) => deactivateAccount(idempotencyKey),
    onSuccess: (result) => {
      toast.success(`Akun dinonaktifkan. Data dihapus setelah ${result.retention_days} hari.`)
      router.replace('/login')
      router.refresh()
    },
  })
}

export function useAccountSessions() {
  return useQuery({
    queryKey: SESSIONS_QUERY_KEY,
    queryFn: listSessions,
    select: (result) => result.sessions,
    retry: false,
  })
}

export function useRevokeSession() {
  const queryClient = useQueryClient()
  const router = useRouter()
  return useMutation({
    mutationFn: (input: { sessionId: string; idempotencyKey: string }) =>
      revokeSession(input.sessionId, input.idempotencyKey),
    onSuccess: async () => {
      toast.success('Sesi lain dicabut. Perangkat itu harus masuk lagi.')
      await queryClient.invalidateQueries({ queryKey: SESSIONS_QUERY_KEY })
      router.refresh()
    },
    onError: (error) => {
      toast.error(error instanceof Error ? error.message : 'Gagal mencabut sesi')
    },
  })
}
