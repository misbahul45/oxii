'use client'

import { api, type JobDetail, type JobEventItem, type JobStatus } from '@oxii/api-client'
import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'

const PAGE_SIZE = 50
const POLL_INTERVAL_MS = 5000
const POLLING_STATUSES: ReadonlySet<JobStatus> = new Set([
  'queued',
  'dispatching',
  'running',
  'retrying',
])
const STATUS_LABELS: Record<JobStatus, string> = {
  queued: 'Menunggu',
  dispatching: 'Mengirim',
  running: 'Berjalan',
  awaiting_approval: 'Menunggu persetujuan',
  retrying: 'Mencoba ulang',
  completed: 'Selesai',
  failed: 'Gagal',
  cancelled: 'Dibatalkan',
  dispatch_failed: 'Pengiriman gagal',
}
const JOB_TYPE_LABELS: Record<string, string> = {
  agent_run: 'Pekerjaan agen',
}
const EVENT_LABELS: Record<string, string> = {
  job_created: 'Pekerjaan diterima',
  job_dispatched: 'Pekerjaan dikirim untuk dieksekusi',
  job_dispatch_failed: 'Pengiriman pekerjaan gagal',
  execution_started: 'Eksekusi dimulai',
  job_completed: 'Pekerjaan selesai',
  job_failed: 'Pekerjaan gagal',
  job_timeout: 'Pekerjaan melewati batas waktu',
  workflow_error: 'Alur kerja gagal',
  job_retry_scheduled: 'Percobaan ulang dijadwalkan',
  lease_recovered: 'Sewa eksekusi dipulihkan',
  evaluation_completed: 'Evaluasi selesai',
  'job.reassigned': 'Pekerjaan dipindahkan',
  'execution.completed.v1': 'Eksekusi selesai',
}
const WORKFLOW_NODE_LABELS: Record<string, string> = {
  validate_input: 'Memvalidasi masukan',
  classify_intent: 'Mengklasifikasikan maksud',
  load_business_context: 'Memuat konteks bisnis',
  route_agent: 'Memilih agen',
  execute_reasoning: 'Menjalankan penalaran',
  evaluate_result: 'Mengevaluasi hasil',
  persist_final_result: 'Menyimpan hasil akhir',
}

function statusLabel(status: JobStatus) {
  return STATUS_LABELS[status] || 'Status tidak diketahui'
}

function jobTypeLabel(jobType: string) {
  return JOB_TYPE_LABELS[jobType] || 'Pekerjaan'
}

function eventLabel(event: JobEventItem) {
  if (event.event_type === 'workflow_node') {
    return WORKFLOW_NODE_LABELS[event.workflow_node ?? ''] || 'Tahap alur kerja'
  }
  return EVENT_LABELS[event.event_type] || 'Pembaruan pekerjaan'
}

function formatTimestamp(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return 'Waktu tidak tersedia'
  return date.toLocaleString('id-ID', { dateStyle: 'medium', timeStyle: 'short' })
}

function attemptPercentage(job: JobDetail) {
  if (job.max_attempts <= 0) return 0
  return Math.min(100, Math.max(0, (job.attempt_count / job.max_attempts) * 100))
}

export function JobMonitor() {
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const jobsQuery = useQuery({
    queryKey: ['copilot', 'job-monitor', 'jobs'],
    queryFn: ({ signal }) => api.listJobs({ page: 1, page_size: PAGE_SIZE, signal }),
    refetchInterval: (query) =>
      query.state.data?.items.some((job) => POLLING_STATUSES.has(job.status))
        ? POLL_INTERVAL_MS
        : false,
    refetchIntervalInBackground: false,
    retry: false,
    staleTime: 0,
  })
  const jobs = jobsQuery.data?.items ?? []
  const selectedJob = jobs.find((job) => job.job_id === selectedId)
  const eventsQuery = useQuery({
    queryKey: ['copilot', 'job-monitor', 'events', selectedId],
    queryFn: ({ signal }) => api.getJobEvents({ id: selectedId ?? '', signal }),
    enabled: Boolean(selectedId),
    refetchInterval: () =>
      selectedJob && POLLING_STATUSES.has(selectedJob.status) ? POLL_INTERVAL_MS : false,
    refetchIntervalInBackground: false,
    retry: false,
    staleTime: 0,
  })
  const events = eventsQuery.data?.items ?? []
  const hasJobsData = jobsQuery.data !== undefined
  const hasEventsData = eventsQuery.data !== undefined
  const refreshing = jobsQuery.isFetching || eventsQuery.isFetching

  function reload() {
    void jobsQuery.refetch()
    if (selectedId) void eventsQuery.refetch()
  }

  return (
    <section aria-labelledby="job-monitor-title" className="flex min-h-0 flex-col gap-4 p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="space-y-1">
          <h2 id="job-monitor-title" className="text-base font-semibold">
            Pekerjaan latar belakang
          </h2>
          <p className="text-sm text-muted-foreground">
            Terpisah dari percakapan Copilot. Panel ini hanya membaca pekerjaan yang sudah ada.
          </p>
        </div>
        <Button type="button" variant="outline" size="sm" onClick={reload} disabled={refreshing}>
          {refreshing ? 'Memperbarui…' : 'Muat ulang'}
        </Button>
      </div>

      {jobsQuery.isPending && !hasJobsData ? <p role="status">Memuat pekerjaan…</p> : null}
      {jobsQuery.isError ? (
        <p role="alert" className="text-sm text-destructive">
          {hasJobsData
            ? 'Pembaruan daftar gagal. Data terakhir tetap ditampilkan.'
            : 'Daftar pekerjaan belum dapat dimuat.'}
        </p>
      ) : null}
      {!jobsQuery.isPending && !jobsQuery.isError && jobs.length === 0 ? (
        <p className="text-sm text-muted-foreground">Belum ada pekerjaan.</p>
      ) : null}

      {jobs.length > 0 ? (
        <div className="grid min-h-0 gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.25fr)]">
          <div className="min-w-0">
            <h3 className="mb-2 text-sm font-medium">Daftar pekerjaan</h3>
            <ul aria-label="Daftar pekerjaan" className="space-y-2">
              {jobs.map((job) => (
                <li key={job.job_id}>
                  <button
                    type="button"
                    aria-label={`Pilih pekerjaan ${job.job_id}`}
                    aria-pressed={selectedId === job.job_id}
                    onClick={() => setSelectedId(job.job_id)}
                    className="flex w-full min-w-0 flex-col gap-2 rounded-lg border p-3 text-left transition-colors hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none aria-pressed:bg-accent"
                  >
                    <span className="flex items-center justify-between gap-2">
                      <span className="truncate font-mono text-xs">{job.job_id}</span>
                      <Badge variant="secondary">{statusLabel(job.status)}</Badge>
                    </span>
                    <span className="text-xs text-muted-foreground">
                      {jobTypeLabel(job.job_type)} · {formatTimestamp(job.updated_at)}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
            {jobsQuery.data && jobsQuery.data.total > jobs.length ? (
              <p className="mt-2 text-xs text-muted-foreground">
                Menampilkan {jobs.length} dari {jobsQuery.data.total} pekerjaan.
              </p>
            ) : null}
          </div>

          <div className="min-w-0">
            {selectedJob ? (
              <section
                aria-label={`Detail pekerjaan ${selectedJob.job_id}`}
                className="space-y-4 rounded-lg border p-3"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h3 className="truncate font-mono text-sm">{selectedJob.job_id}</h3>
                    <p className="text-xs text-muted-foreground">
                      {jobTypeLabel(selectedJob.job_type)}
                    </p>
                  </div>
                  <Badge variant="secondary">{statusLabel(selectedJob.status)}</Badge>
                </div>

                <div className="space-y-2">
                  <div className="flex items-center justify-between gap-2 text-xs">
                    <span>Percobaan</span>
                    <span className="tabular-nums">
                      {selectedJob.attempt_count} dari {selectedJob.max_attempts}
                    </span>
                  </div>
                  <Progress
                    value={attemptPercentage(selectedJob)}
                    aria-label="Penggunaan percobaan"
                  />
                  <p className="text-xs text-muted-foreground">
                    Percobaan {selectedJob.attempt_count} dari {selectedJob.max_attempts}
                  </p>
                </div>

                <dl className="grid grid-cols-1 gap-2 text-xs sm:grid-cols-2">
                  <div>
                    <dt className="text-muted-foreground">Dibuat</dt>
                    <dd>{formatTimestamp(selectedJob.created_at)}</dd>
                  </div>
                  <div>
                    <dt className="text-muted-foreground">Diperbarui</dt>
                    <dd>{formatTimestamp(selectedJob.updated_at)}</dd>
                  </div>
                </dl>

                <div className="space-y-2">
                  <h4 className="text-sm font-medium">Peristiwa tercatat</h4>
                  {eventsQuery.isPending && !hasEventsData ? (
                    <p role="status" className="text-xs text-muted-foreground">
                      Memuat peristiwa…
                    </p>
                  ) : null}
                  {eventsQuery.isError ? (
                    <p role="alert" className="text-xs text-destructive">
                      {hasEventsData
                        ? 'Pembaruan peristiwa gagal. Data terakhir tetap ditampilkan.'
                        : 'Peristiwa pekerjaan belum dapat dimuat.'}
                    </p>
                  ) : null}
                  {!eventsQuery.isPending && !eventsQuery.isError && events.length === 0 ? (
                    <p className="text-xs text-muted-foreground">Belum ada peristiwa tercatat.</p>
                  ) : null}
                  {events.length > 0 ? (
                    <ol aria-label="Peristiwa pekerjaan" className="space-y-2">
                      {events.map((event) => (
                        <li
                          key={event.event_id}
                          className="flex items-start justify-between gap-3 border-l pl-3 text-xs"
                        >
                          <span>{eventLabel(event)}</span>
                          <time
                            className="shrink-0 text-muted-foreground"
                            dateTime={event.created_at}
                          >
                            {formatTimestamp(event.created_at)}
                          </time>
                        </li>
                      ))}
                    </ol>
                  ) : null}
                </div>
              </section>
            ) : selectedId ? (
              <p role="status" className="text-sm text-muted-foreground">
                Pekerjaan yang dipilih tidak ada dalam daftar terbaru. Muat ulang atau pilih
                pekerjaan lain.
              </p>
            ) : (
              <p className="text-sm text-muted-foreground">
                Pilih pekerjaan untuk melihat kemajuan dan peristiwa tercatat.
              </p>
            )}
          </div>
        </div>
      ) : null}
    </section>
  )
}
