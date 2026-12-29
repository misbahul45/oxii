'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

import { WorkspacePage } from '@/features/workspace/components/workspace-page'
import { requireAuth } from '@/lib/auth/route-guard'

export default function WorkspaceRoute() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login?next=%2Fworkspace'))
  }, [router])

  return <WorkspacePage />
}
