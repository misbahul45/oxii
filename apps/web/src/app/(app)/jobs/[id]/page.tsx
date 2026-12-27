'use client'

import { requireAuth } from '@/lib/auth/route-guard'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { JobDetailPage } from '@/features/jobs/components/job-detail'

export default function JobDetailRoute() {
  const router = useRouter()
  useEffect(() => {
    requireAuth().catch(() => router.replace('/login'))
  }, [router])

  return <JobDetailPage />
}

