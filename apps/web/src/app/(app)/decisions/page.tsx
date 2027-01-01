'use client'

import { requireAuth } from '@/lib/auth/route-guard'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { DecisionsPage } from '@/features/decisions/components/decisions-page'

export default function DecisionsRoute() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login?next=%2Fdecisions'))
  }, [router])

  return <DecisionsPage />
}
