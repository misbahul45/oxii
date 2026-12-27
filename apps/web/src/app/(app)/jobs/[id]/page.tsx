import { requireAuth } from '@/lib/auth/route-guard'
import { useEffect } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { JobDetailPage } from '@/features/jobs/components/job-detail'

export default function JobDetailRoute() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const id = searchParams.get('id')

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login'))
  }, [router, id])

  const onBack = () => {
    router.push('/jobs')
  }

  return <JobDetailPage onBack={onBack} />
}