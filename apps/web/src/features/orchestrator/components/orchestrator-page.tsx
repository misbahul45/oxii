'use client'

import { useRouter } from 'next/navigation'
import { requireAuth } from '@/lib/auth/route-guard'
import { useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { useState } from 'react'
import { bffRequest } from '@/lib/api/bff-client'
import { JobStatus } from '@/lib/types/api'
import { Toaster as Sonner } from '@/components/ui/sonner'
import { ExecutionTimeline } from '@/features/orchestrator/components/execution-timeline'

export default function OrchestratorPage() {
  const router = useRouter()

  // Check authentication on client mount
  useEffect(() => {
    requireAuth().catch(() => router.replace('/login'))
  }, [router])

  const [jobId, setJobId] = useState<string | null>(null)
  const [refreshCount, setRefreshCount] = useState(0)

  const refreshExecution = async () => {
    setRefreshCount((c) => c + 1)
  }

  return (
    <main className="flex-1 p-6">
      <div className="mx-auto max-w-3xl">
        <Card>
          <CardHeader>
            <CardTitle>Orchestrator</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {/* Job Selection / Status Overview */}
              <div>
                <p className="text-sm text-muted-foreground">Job ID</p>
                <div className="mt-2">
                  {jobId ? (
                    <button
                      onClick={() => setJobId(null)}
                      className="underline underline-offset-1 hover:text-primary text-sm"
                    >
                      Remove job
                    </button>
                  ) : (
                    <p className="text-muted-foreground text-sm cursor-pointer hover:underline"
                      onClick={() =>
                        bffRequest<{ job_id: string }>('/api/v1/jobs', {
                          method: 'POST',
                          body: { task: 'Orchestrate execution' },
                        }).then((data) => setJobId(data.job_id))
                      }
                    >
                      Submit new execution
                    </p>
                  )}
                </div>
              </div>

              {/* Execution Timeline */}
              <div>
                <ExecutionTimeline jobId={jobId} />
              </div>
            </div>

            {/* Refresh button */}
            {jobId && (
              <div className="mt-4">
                <button
                  onClick={refreshExecution}
                  className="w-full flex items-center justify-center gap-2"
                >
                  <Loader2 className="animate-spin size-4" aria-hidden="true" />
                  Refresh {++refreshCount}
                </button>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </main>
  )
}