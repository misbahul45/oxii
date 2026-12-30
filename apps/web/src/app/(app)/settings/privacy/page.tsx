'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

import { PrivacySecurityPage } from '@/features/settings-security/components/privacy-security-page'
import { requireAuth } from '@/lib/auth/route-guard'

export default function SettingsPrivacyRoute() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login'))
  }, [router])

  return <PrivacySecurityPage />
}
