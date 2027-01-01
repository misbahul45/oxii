'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

import { IntegrationsPage } from '@/features/integrations/components/integrations-page'
import { requireAuth } from '@/lib/auth/route-guard'

export default function IntegrationsRoute() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login?next=%2Fintegrations'))
  }, [router])

  return <IntegrationsPage />
}
