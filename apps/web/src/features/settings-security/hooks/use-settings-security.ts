'use client'

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useRef } from 'react'

import {
  fetchConsentEnforcement,
  fetchConsentOverview,
  grantOptionalConsent,
  lookupConsentRequest,
  revokeAiConsent,
  revokeOptionalConsent,
} from '../api/settings-security.api'
import type {
  GrantConsentBody,
  RevokeAiConsentBody,
  RevokeConsentBody,
} from '../schemas/settings-security.schema'

export const CONSENT_OVERVIEW_KEY = ['settings-security', 'consents'] as const
export const consentEnforcementKey = (purpose: string) =>
  ['settings-security', 'enforcement', purpose] as const

export function useIdempotencyKeyStore() {
  const keysRef = useRef<Map<string, string>>(new Map())

  const getKey = (signature: string): string => {
    const existing = keysRef.current.get(signature)
    if (existing) return existing
    const created = crypto.randomUUID()
    keysRef.current.set(signature, created)
    return created
  }

  const clearKey = (signature: string): void => {
    keysRef.current.delete(signature)
  }

  return { getKey, clearKey }
}

export function useConsentOverview(limit = 50) {
  return useQuery({
    queryKey: [...CONSENT_OVERVIEW_KEY, limit],
    queryFn: ({ signal }) => fetchConsentOverview(limit, signal),
    staleTime: 0,
  })
}

export function useConsentEnforcement(purpose: string, enabled = true) {
  return useQuery({
    queryKey: consentEnforcementKey(purpose),
    queryFn: ({ signal }) => fetchConsentEnforcement(purpose, signal),
    enabled,
    staleTime: 0,
  })
}

export function useLookupConsentRequest(requestId: string) {
  return useQuery({
    queryKey: ['settings-security', 'lookup', requestId],
    queryFn: ({ signal }) => lookupConsentRequest(requestId, signal),
    enabled: false,
    retry: false,
  })
}

export function useRevokeOptionalConsent() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { body: RevokeConsentBody; idempotencyKey: string }) =>
      revokeOptionalConsent({
        body: input.body,
        idempotencyKey: input.idempotencyKey,
        requestId: crypto.randomUUID(),
      }),
    onSuccess: async (_result, variables) => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: CONSENT_OVERVIEW_KEY }),
        queryClient.invalidateQueries({
          queryKey: consentEnforcementKey(variables.body.purpose),
        }),
      ])
    },
  })
}

export function useRevokeAiConsent() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { body: RevokeAiConsentBody; idempotencyKey: string }) =>
      revokeAiConsent({
        body: input.body,
        idempotencyKey: input.idempotencyKey,
        requestId: crypto.randomUUID(),
      }),
    onSuccess: async (_result, variables) => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: CONSENT_OVERVIEW_KEY }),
        queryClient.invalidateQueries({
          queryKey: consentEnforcementKey(variables.body.purpose),
        }),
      ])
    },
  })
}

export function useGrantOptionalConsent() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: { purpose: string; body: GrantConsentBody; idempotencyKey: string }) =>
      grantOptionalConsent({
        purpose: input.purpose,
        body: input.body,
        idempotencyKey: input.idempotencyKey,
        requestId: crypto.randomUUID(),
      }),
    onSuccess: async (_result, variables) => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: CONSENT_OVERVIEW_KEY }),
        queryClient.invalidateQueries({
          queryKey: consentEnforcementKey(variables.purpose),
        }),
      ])
    },
  })
}
