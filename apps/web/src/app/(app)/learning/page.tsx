'use client'

import { requireAuth } from '@/lib/auth/route-guard'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { LearningPage } from '@/features/learning/components/learning-page'

export default function LearningRoute() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login'))
  }, [router])

  return <LearningPage />
}
