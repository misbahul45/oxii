'use client'

import { useRouter } from 'next/navigation'
import { useEffect } from 'react'

import { InvitationRespondPage } from '@/features/team/components/invitation-respond-page'
import { requireAuth } from '@/lib/auth/route-guard'

export default function TeamInvitationsRoute() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login?next=%2Fteam%2Finvitations'))
  }, [router])

  return <InvitationRespondPage />
}
