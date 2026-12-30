'use client'

import { requireAuth } from '@/lib/auth/route-guard'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { KnowledgeGraphPage } from '@/features/knowledge-graph/components/knowledge-graph-page'

export default function KnowledgeGraphRoute() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login'))
  }, [router])

  return <KnowledgeGraphPage />
}
