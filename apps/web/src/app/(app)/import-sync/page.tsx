'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

import { ImportSyncPage } from '@/features/import-sync/components/import-sync-page'
import { requireAuth } from '@/lib/auth/route-guard'

export default function ImportSyncRoute() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login?next=%2Fimport-sync'))
  }, [router])

  return <ImportSyncPage />
}
