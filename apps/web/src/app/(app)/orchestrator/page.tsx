'use client'

import { requireAuth } from '@/lib/auth/route-guard'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import OrchestratorPage from '@/features/orchestrator/components/orchestrator-page'

export default function OrchestratorRoute() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login'))
  }, [router])

  return <OrchestratorPage />
}

