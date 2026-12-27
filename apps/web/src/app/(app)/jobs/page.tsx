import { requireAuth } from '@/lib/auth/route-guard'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { JobList } from '@/features/jobs/components/job-list'

export default function JobsListRoute() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login'))
  }, [router])

  return <JobList onStatusFilterChange={() => {}} onJobDetail={() => {}} />
}