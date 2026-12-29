'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

import { AccountSecurityPage } from '@/features/auth/account-security/components/account-security-page'
import { requireAuth } from '@/lib/auth/route-guard'

export default function AccountSecurityRoute() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login'))
  }, [router])

  return <AccountSecurityPage />
}
