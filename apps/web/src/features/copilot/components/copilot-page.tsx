'use client'

import { useRouter } from 'next/navigation'
import { requireAuth } from '@/lib/auth/route-guard'
import { useEffect, useState } from 'react'
import { bffRequest } from '@/lib/api/bff-client'
import { JobStatus } from '@/lib/types/api'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { TaskInput } from '@/features/copilot/components/task-input'
import { CopilotPanel } from '@/features/copilot/components/copilot-panel'

export default function CopilotPage() {
  const router = useRouter()

  // Check authentication on client mount
  useEffect(() => {
    requireAuth().catch(() => router.replace('/login'))
  }, [router])

  const [jobId, setJobId] = useState<string | null>(null)

  const handleSubmit = async (values: { task: string }) => {
    const result = await bffRequest<{
      job_id: string
      status: JobStatus
      request_id: string
    }>('/api/v1/jobs', {
      method: 'POST',
      body: { task: values.task },
    })
    setJobId(result.job_id)
  }

  return (
    <main className="flex-1 p-6">
      <div className="mx-auto max-w-3xl">
        <Card>
          <CardHeader>
            <CardTitle>Copilot</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {/* Task Input */}
              <div>
                <TaskInput
                  onSubmit={handleSubmit}
                  error={null}
                />
              </div>

              {/* Job Status Panel */}
              <div>
                <CopilotPanel
                  jobId={jobId}
                  onRefresh={() => setJobId(null)}
                />
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </main>
  )
}