'use client'

import { useJobsList } from '@/features/jobs/hooks/use-jobs'
import { requireAuth } from '@/lib/auth/route-guard'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Table } from '@/components/ui/table'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import { Button } from '@/components/ui/button'
import { Loader2 } from 'lucide-react'
import { useSearchParams, usePathname } from 'next/navigation'
import { formatDate } from '@/lib/format'

interface JobListProps {
  onJobDetail: (jobId: string) => void
  onStatusFilterChange: (status: JobStatus | undefined) => void
}

export function JobList({ onJobDetail, onStatusFilterChange }: JobListProps) {
  const pathname = usePathname()
  const searchParams = useSearchParams()
  const statusFilter = searchParams.get('status') as JobStatus | undefined

  // Check auth
  useEffect(() => {
    requireAuth().catch(() => {
      const router = useRouter()
      router.replace('/login')
    })
  }, [pathname])

  const { jobs, total, page, pageSize, isLoading, error, status: filterStatus } =
    useJobsList(page, 10, statusFilter)

  const [localStatusFilter, setLocalStatusFilter] = useState<JobStatus | undefined>(
    filterStatus
  )

  useEffect(() => {
    setLocalStatusFilter(statusFilter)
  }, [statusFilter])

  if (isLoading) {
    return (
      <div className="min-h-svh flex flex-col items-center justify-center py-12">
        <Loader2 className="animate-spin text-primary" aria-hidden="true" />
        <p className="mt-4 text-lg text-muted-foreground">Loading jobs...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="p-6 bg-red-50 border border-red-200 rounded-md">
        <p className="text-red-600">{error}</p>
      </div>
    )
  }

  return (
    <main className="flex-1 py-6">
      <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
        <Card>
          <CardHeader>
            <CardTitle>Jobs</CardTitle>
          </CardHeader>
          <CardContent>
            {/* Status Filters */}
            <div className="mb-6">
              <Tabs defaultValue="all" className="w-full">
                <TabsList className="border-b">
                  <TabsTrigger value="all" className="flex items-center justify-between py-2 px-1 text-sm font-medium">
                    All
                    {localStatusFilter === 'all' && (
                      <span className="bg-primary/20 px-2 rounded text-xs text-primary">
                        active
                      </span>
                    )}
                  </TabsTrigger>
                  <TabsTrigger
                    value="queued"
                    className="flex items-center justify-between py-2 px-1 text-sm font-medium"
                  >
                    Queued
                  </TabsTrigger>
                  <TabsTrigger
                    value="running"
                    className="flex items-center justify-between py-2 px-1 text-sm font-medium"
                  >
                    Running
                  </TabsTrigger>
                  <TabsTrigger
                    value="completed"
                    className="flex items-center justify-between py-2 px-1 text-sm font-medium"
                  >
                    Completed
                  </TabsTrigger>
                  <TabsTrigger
                    value="failed"
                    className="flex items-center justify-between py-2 px-1 text-sm font-medium"
                  >
                    Failed
                  </TabsTrigger>
                  <TabsTrigger
                    value="dispatch_failed"
                    className="flex items-center justify-between py-2 px-1 text-sm font-medium"
                  >
                    Dispatch Failed
                  </TabsTrigger>
                </TabsList>
              </Tabs>
            </div>

            {/* Job Table */}
            <div>
              {total === 0
                ? (
                  <div className="py-8 text-center text-muted-foreground">
                    No jobs found
                  </div>
                )
                : (
                  <Table>
                    <Table.Table>
                      <Table.Table.Header>
                        <Table.Table.Row>
                          <Table.Table.Head>Task</Table.Table.Head>
                          <Table.Table.Head>Status</Table.Table.Head>
                          <Table.Table.Head>Created</Table.Table.Head>
                          <Table.Table.Head>Attempts</Table.Table.Head>
                          <Table.Table.Head>Duration</Table.Table.Head>
                          <Table.Table.Head>Actions</Table.Table.Head>
                        </Table.Table.Row>
                      </Table.Table.Header>
                      <Table.Table.Body>
                        {jobs.map((job) => (
                          <Table.Table.Row key={job.id}>
                            <Table.Table.Cell className="font-medium">
                              {job.task?.substring(0, 40)}{job.task?.length > 40 && '...'}
                            </Table.Table.Cell>
                            <Table.Table.Cell>
                              <span className="font-semibold">
                                <StatusBadge status={job.status} size="sm" />
                              </span>
                            </Table.Table.Cell>
                            <Table.Table.Cell>
                              {formatDate(job.created_at)}
                            </Table.Table.Cell>
                            <Table.Table.Cell>
                              {job.attempt_count}/{job.max_attempts}
                            </Table.Table.Cell>
                            <Table.Table.Cell>
                              {job.started_at && job.completed_at ? (
                                `${Math.round(
                                  (new Date(job.completed_at).getTime() -
                                    new Date(job.started_at).getTime()) /
                                    1000
                                )}s`
                              ) : '—'
                            }
                            </Table.Table.Cell>
                            <Table.Table.Cell>
                              <button
                                onClick={() => onJobDetail(job.id)}
                                className="underline underline-offset-1 hover:text-primary text-sm flex items-center gap-1"
                                aria-label="View job details"
                              >
                                View
                              </button>
                            </Table.Table.Cell>
                          </Table.Table.Row>
                        ))}
                      </Table.Table.Body>
                    </Table.Table>
                  </Table>
                )}

              {/* Pagination */}
              {total > pageSize && (
                <div className="mt-6 flex items-center justify-between">
                  <p className="text-xs text-muted-foreground">
                    Page {page} of {Math.ceil(total / pageSize)}
                  </p>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="flex items-center gap-1"
                  >
                    <Loader2 className="size-3 animate-spin" aria-hidden="true" />
                    Loading more…
                  </Button>
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </main>
  )
}