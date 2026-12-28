'use client'

import { useMutation } from '@tanstack/react-query'
import { useRouter } from 'next/navigation'
import { toast } from 'sonner'

import { safeNextPath } from '@/lib/auth/route-guard'

import { loginWithPassword, logoutSession } from '../api/auth.api'

export function useLogin(nextPath: string) {
  const router = useRouter()
  return useMutation({
    mutationFn: loginWithPassword,
    onSuccess: (user) => {
      toast.success(`Signed in as ${user.email}`)
      router.replace(safeNextPath(nextPath))
      router.refresh()
    },
    onError: (error) => {
      toast.error(error instanceof Error ? error.message : 'Sign in failed')
    },
  })
}

export function useLogout() {
  const router = useRouter()
  return useMutation({
    mutationFn: logoutSession,
    onSuccess: () => {
      router.replace('/login')
      router.refresh()
    },
    onError: (error) => {
      toast.error(error instanceof Error ? error.message : 'Sign out failed')
    },
  })
}
