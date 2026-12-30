'use client'

import { Suspense, useEffect } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'

import { MemberRemovePage } from '@/features/team/components/member-remove-page'
import { requireAuth } from '@/lib/auth/route-guard'

function MemberRemoveRouteContent() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const initialMemberId = searchParams.get('memberId') ?? ''

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login?next=%2Fteam%2Fmembers%2Fremove'))
  }, [router])

  return <MemberRemovePage initialMemberId={initialMemberId} />
}

export default function MemberRemoveRoute() {
  return (
    <Suspense
      fallback={
        <div className="flex flex-1 flex-col items-center justify-center py-12">
          <p role="status" className="text-sm text-muted-foreground">
            Loading member removal…
          </p>
        </div>
      }
    >
      <MemberRemoveRouteContent />
    </Suspense>
  )
}
