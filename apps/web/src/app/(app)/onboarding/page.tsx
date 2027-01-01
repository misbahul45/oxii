'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

import { OnboardingPage } from '@/features/onboarding/components/onboarding-page'
import { requireAuth } from '@/lib/auth/route-guard'

export default function OnboardingRoute() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login?next=%2Fonboarding'))
  }, [router])

  return <OnboardingPage />
}
