'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

import { KnowledgePage } from '@/features/knowledge/components/knowledge-page'
import { requireAuth } from '@/lib/auth/route-guard'

export default function KnowledgeRoute() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login?next=%2Fknowledge'))
  }, [router])

  return <KnowledgePage />
}
