'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

import { OnboardingProfilePage } from '@/features/onboarding/components/onboarding-profile-page'
import { requireAuth } from '@/lib/auth/route-guard'

export default function OnboardingProfileRoute() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login?next=%2Fonboarding%2Fprofile'))
  }, [router])

  return <OnboardingProfilePage />
}
