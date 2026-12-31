'use client'

import { useMutation } from '@tanstack/react-query'
import { useRouter } from 'next/navigation'
import { toast } from 'sonner'

import { safeNextPath } from '@/lib/auth/route-guard'

import {
  confirmPasswordReset,
  loginWithPassword,
  logoutSession,
  requestEmailVerification,
  requestPasswordReset,
  requestRegistration,
  type RegistrationInput,
} from '../api/auth.api'

export function useLogin(nextPath: string) {
  const router = useRouter()
  return useMutation({
    mutationFn: loginWithPassword,
    onSuccess: (user) => {
      toast.success(`Signed in as ${user.email}`)
      router.replace(user.role === 'ADMIN' ? '/admin/plans' : safeNextPath(nextPath))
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

export function useRegister() {
  return useMutation({
    mutationFn: (input: { values: RegistrationInput; idempotencyKey: string }) =>
      requestRegistration(input.values, input.idempotencyKey),
  })
}

export function useRequestEmailVerification() {
  return useMutation({
    mutationFn: (input: { token: string; idempotencyKey: string }) =>
      requestEmailVerification(input.token, input.idempotencyKey),
  })
}

export function useRequestPasswordReset() {
  return useMutation({
    mutationFn: (input: { email: string; idempotencyKey: string }) =>
      requestPasswordReset(input.email, input.idempotencyKey),
  })
}

export function useConfirmPasswordReset() {
  return useMutation({
    mutationFn: (input: { token: string; password: string; idempotencyKey: string }) =>
      confirmPasswordReset({ token: input.token, password: input.password }, input.idempotencyKey),
  })
}
