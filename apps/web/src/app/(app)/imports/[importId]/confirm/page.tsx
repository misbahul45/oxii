'use client'

import { useEffect } from 'react'
import { useParams, useRouter } from 'next/navigation'

import { ImportConfirmPage } from '@/features/import-sync/components/import-confirm-page'
import { requireAuth } from '@/lib/auth/route-guard'

export default function ImportConfirmRoute() {
  const router = useRouter()
  const params = useParams<{ importId: string }>()
  const importId = params.importId

  useEffect(() => {
    requireAuth().catch(() =>
      router.replace(`/login?next=${encodeURIComponent(`/imports/${importId}/confirm`)}`),
    )
  }, [router, importId])

  return <ImportConfirmPage importId={importId} />
}
