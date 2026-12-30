'use client'

import { requireAuth } from '@/lib/auth/route-guard'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { PersonalizationPage } from '@/features/personalization/components/personalization-page'

export default function PersonalizationRoute() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login'))
  }, [router])

  return <PersonalizationPage />
}
