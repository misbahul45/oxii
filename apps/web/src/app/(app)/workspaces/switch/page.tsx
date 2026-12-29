'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

import { WorkspaceSwitchPage } from '@/features/workspace/components/workspace-switch-page'
import { requireAuth } from '@/lib/auth/route-guard'

export default function WorkspaceSwitchRoute() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login?next=%2Fworkspaces%2Fswitch'))
  }, [router])

  return <WorkspaceSwitchPage />
}
