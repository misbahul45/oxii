'use client'

import { useEffect } from 'react'
import { useParams, useRouter } from 'next/navigation'

import { IntegrationsPage } from '@/features/integrations/components/integrations-page'
import { requireAuth } from '@/lib/auth/route-guard'

export default function IntegrationDisconnectRoute() {
  const router = useRouter()
  const params = useParams<{ integrationId: string }>()

  useEffect(() => {
    requireAuth().catch(() =>
      router.replace(`/login?next=${encodeURIComponent(`/integrations/${params.integrationId}/disconnect`)}`),
    )
  }, [router, params.integrationId])

  return <IntegrationsPage />
}
