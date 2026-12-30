'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

import { AiConsentRevokePage } from '@/features/settings-security/components/ai-consent-revoke-page'
import { requireAuth } from '@/lib/auth/route-guard'

export default function SettingsConsentRevokeRoute() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login'))
  }, [router])

  return <AiConsentRevokePage />
}
