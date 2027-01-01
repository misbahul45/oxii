'use client'

import { requireAuth } from '@/lib/auth/route-guard'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { PolicyPage } from '@/features/decisions/components/policy-page'

export default function PolicyRoute() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login?next=%2Fpolicy'))
  }, [router])

  return <PolicyPage />
}
