'use client'

import { Loader2 } from 'lucide-react'
import { useState, type FormEvent } from 'react'

import { ErrorState } from '@/components/shared/error-state'
import { PageHeader } from '@/components/shared/page-header'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

import { useCurrentWorkspace } from '@/features/workspace/hooks/use-workspace'

import { useExecuteAction, useRetryExecution } from '../hooks/use-execution'
import { executionExecuteBodySchema } from '../schemas/execution.schema'
import type { ExecutionStep } from '../schemas/execution.schema'

function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof Error && error.message.trim().length > 0) return error.message
  return fallback
}

function StepTimeline({ steps }: { steps: ExecutionStep[] }) {
  return (
    <ol className="flex flex-col gap-1 text-sm">
      {steps.map((step) => (
        <li key={step.step_id} className="flex flex-wrap items-center gap-2">
          <span className="font-mono text-xs">{step.name}</span>
          <Badge variant={step.status === 'completed' ? 'secondary' : 'outline'}>
            {step.status}
          </Badge>
          <span className="text-xs text-muted-foreground">
            percobaan {step.attempts}/{step.max_attempts}
          </span>
        </li>
      ))}
    </ol>
  )
}

export function ExecutionPage() {
  const workspaceQuery = useCurrentWorkspace()
  const workspaceSlug = workspaceQuery.data?.workspace_slug
  const executeMutation = useExecuteAction()
  const retryMutation = useRetryExecution()
  const [actionId, setActionId] = useState('')
  const [formError, setFormError] = useState<string | null>(null)
  const execution = executeMutation.data
  const retried = retryMutation.data
  const steps = retried?.steps ?? execution?.steps ?? []
  const hasFailedStep = steps.some((step) => step.status === 'failed')

  function handleExecute(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!workspaceSlug) return
    setFormError(null)
    const parsed = executionExecuteBodySchema.safeParse({
      workspace_slug: workspaceSlug,
      action_id: actionId.trim(),
    })
    if (!parsed.success) {
      setFormError(parsed.error.issues[0]?.message ?? 'Eksekusi tidak valid.')
      return
    }
    executeMutation.mutate(
      { body: parsed.data, idempotencyKey: crypto.randomUUID() },
      {
        onError: (error) =>
          setFormError(errorMessage(error, 'Eksekusi tidak dapat dijalankan. Coba lagi.')),
      },
    )
  }

  function handleRetry() {
    if (!workspaceSlug || !execution) return
    retryMutation.mutate({
      executionId: execution.execution_id,
      body: { workspace_slug: workspaceSlug },
      idempotencyKey: crypto.randomUUID(),
    })
  }

  if (workspaceQuery.isLoading) {
    return (
      <main className="flex flex-1 flex-col items-center justify-center py-12">
        <Loader2 className="size-6 animate-spin text-primary" aria-hidden="true" />
        <p role="status">Memuat ruang kerja…</p>
      </main>
    )
  }

  if (workspaceQuery.error || !workspaceSlug) {
    return (
      <main className="flex-1 p-6">
        <div className="mx-auto max-w-3xl">
          <ErrorState
            title="Ruang kerja aktif tidak tersedia"
            description={errorMessage(
              workspaceQuery.error,
              'Pilih ruang kerja aktif terlebih dahulu sebelum menjalankan eksekusi.',
            )}
            retryHref="/workspaces/switch"
            retryLabel="Ganti ruang kerja"
          />
        </div>
      </main>
    )
  }

  return (
    <main className="flex flex-1 flex-col gap-6 p-6">
      <PageHeader
        title="Eksekusi"
        description={`Eksekusi aksi yang sudah disetujui untuk ruang kerja ${workspaceQuery.data?.name ?? workspaceSlug}. Persetujuan, versi kebijakan, dan harga terbaru selalu divalidasi ulang.`}
      />

      <Card>
        <CardHeader>
          <CardTitle>Jalankan aksi yang disetujui</CardTitle>
          <CardDescription>
            Hanya aksi berstatus disetujui dengan persetujuan yang masih berlaku yang dapat
            dijalankan, tepat satu kali.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleExecute} className="flex flex-col gap-3">
            {formError ? (
              <Alert variant="destructive">
                <AlertTitle>Eksekusi gagal</AlertTitle>
                <AlertDescription>{formError}</AlertDescription>
              </Alert>
            ) : null}
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="execution-action-id">ID aksi</Label>
              <Input
                id="execution-action-id"
                value={actionId}
                onChange={(event) => setActionId(event.target.value)}
                autoComplete="off"
                disabled={executeMutation.isPending}
              />
            </div>
            <div>
              <Button type="submit" disabled={executeMutation.isPending}>
                {executeMutation.isPending ? 'Menjalankan…' : 'Jalankan eksekusi'}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {execution ? (
        <Card>
          <CardHeader>
            <CardTitle className="flex flex-wrap items-center gap-2">
              Hasil eksekusi
              <Badge variant="secondary">{retried?.status ?? execution.status}</Badge>
            </CardTitle>
            <CardDescription>
              Keputusan {execution.decision_id} · versi kebijakan {execution.policy_version} ·
              harga {execution.result.from_amount} menjadi {execution.result.to_amount} (
              {execution.result.reason}).
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-3">
            <StepTimeline steps={steps} />
            {hasFailedStep ? (
              <div>
                <Button
                  type="button"
                  variant="outline"
                  disabled={retryMutation.isPending}
                  onClick={handleRetry}
                >
                  {retryMutation.isPending ? 'Melanjutkan…' : 'Coba lagi langkah gagal'}
                </Button>
              </div>
            ) : null}
            {retryMutation.error ? (
              <Alert variant="destructive">
                <AlertTitle>Percobaan ulang gagal</AlertTitle>
                <AlertDescription>
                  {errorMessage(
                    retryMutation.error,
                    'Langkah gagal tidak dapat dilanjutkan dengan aman.',
                  )}
                </AlertDescription>
              </Alert>
            ) : null}
          </CardContent>
        </Card>
      ) : null}
    </main>
  )
}
