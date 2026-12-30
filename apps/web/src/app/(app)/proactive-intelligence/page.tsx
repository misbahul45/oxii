'use client'

import { requireAuth } from '@/lib/auth/route-guard'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { SignalsPage } from '@/features/signals/components/signals-page'

export default function ProactiveIntelligenceRoute() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login'))
  }, [router])

  return <SignalsPage />
}
