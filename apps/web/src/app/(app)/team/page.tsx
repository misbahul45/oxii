'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

import { TeamPage } from '@/features/team/components/team-page'
import { requireAuth } from '@/lib/auth/route-guard'

export default function TeamRoute() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login?next=%2Fteam'))
  }, [router])

  return <TeamPage />
}
