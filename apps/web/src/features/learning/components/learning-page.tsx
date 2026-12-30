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
import { Textarea } from '@/components/ui/textarea'

import { useCurrentWorkspace } from '@/features/workspace/hooks/use-workspace'

import { useDraftHypothesis, useReviewHypothesis } from '../hooks/use-learning'
import { learningDraftBodySchema } from '../schemas/learning.schema'

function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof Error && error.message.trim().length > 0) return error.message
  return fallback
}

export function LearningPage() {
  const workspaceQuery = useCurrentWorkspace()
  const workspaceSlug = workspaceQuery.data?.workspace_slug
  const draftMutation = useDraftHypothesis()
  const reviewMutation = useReviewHypothesis()
  const [outcomeId, setOutcomeId] = useState('')
  const [expectedVersion, setExpectedVersion] = useState('')
  const [text, setText] = useState('')
  const [formError, setFormError] = useState<string | null>(null)
  const hypothesis = draftMutation.data
  const reviewed = reviewMutation.data

  function handleDraft(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!workspaceSlug) return
    setFormError(null)
    const parsed = learningDraftBodySchema.safeParse({
      workspace_slug: workspaceSlug,
      outcome_id: outcomeId.trim(),
      expected_version: Number(expectedVersion),
      text,
    })
    if (!parsed.success) {
      setFormError(parsed.error.issues[0]?.message ?? 'Hipotesis tidak valid.')
      return
    }
    draftMutation.mutate(
      { body: parsed.data, idempotencyKey: crypto.randomUUID() },
      {
        onError: (error) =>
          setFormError(errorMessage(error, 'Hipotesis tidak dapat dibuat. Coba lagi.')),
      },
    )
  }

  function handleReview(decision: 'accept' | 'reject') {
    if (!workspaceSlug || !hypothesis) return
    reviewMutation.mutate({
      hypothesisId: hypothesis.hypothesis_id,
      body: { workspace_slug: workspaceSlug, decision },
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
              'Pilih ruang kerja aktif terlebih dahulu sebelum membuka pembelajaran.',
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
        title="Pembelajaran"
        description={`Hipotesis perbaikan dari hasil evaluasi terverifikasi untuk ruang kerja ${workspaceQuery.data?.name ?? workspaceSlug}. Tinjauan tidak mengubah perilaku produksi secara otomatis.`}
      />

      <Card>
        <CardHeader>
          <CardTitle>Buat hipotesis perbaikan</CardTitle>
          <CardDescription>
            Hipotesis harus tertaut ke hasil evaluasi yang selesai dengan versi sumber yang
            masih berlaku.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleDraft} className="flex flex-col gap-3">
            {formError ? (
              <Alert variant="destructive">
                <AlertTitle>Hipotesis tidak valid</AlertTitle>
                <AlertDescription>{formError}</AlertDescription>
              </Alert>
            ) : null}
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="learning-outcome-id">ID hasil evaluasi</Label>
                <Input
                  id="learning-outcome-id"
                  value={outcomeId}
                  onChange={(event) => setOutcomeId(event.target.value)}
                  autoComplete="off"
                  disabled={draftMutation.isPending}
                />
              </div>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="learning-expected-version">Versi sumber yang diharapkan</Label>
                <Input
                  id="learning-expected-version"
                  type="number"
                  min={1}
                  step={1}
                  value={expectedVersion}
                  onChange={(event) => setExpectedVersion(event.target.value)}
                  disabled={draftMutation.isPending}
                />
              </div>
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="learning-text">Teks hipotesis</Label>
              <Textarea
                id="learning-text"
                value={text}
                onChange={(event) => setText(event.target.value)}
                rows={3}
                disabled={draftMutation.isPending}
              />
            </div>
            <div>
              <Button type="submit" disabled={draftMutation.isPending}>
                {draftMutation.isPending ? 'Membuat…' : 'Buat hipotesis'}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {hypothesis ? (
        <Card>
          <CardHeader>
            <CardTitle className="flex flex-wrap items-center gap-2">
              Hipotesis terbaru
              <Badge variant="secondary">{reviewed?.status ?? hypothesis.status}</Badge>
            </CardTitle>
            <CardDescription>
              Tertaut ke hasil evaluasi {hypothesis.outcome_id} versi sumber{' '}
              {hypothesis.source_version} dengan versi kebijakan {hypothesis.policy_version}.
              Kebijakan produksi yang aktif tidak berubah oleh pembuatan atau tinjauan
              hipotesis ini.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-3">
            <p className="text-sm leading-relaxed">{hypothesis.text}</p>
            {reviewed ? (
              <p className="text-sm text-muted-foreground">
                Keputusan tinjauan: {reviewed.decision} oleh {reviewed.reviewer_id} pada{' '}
                {reviewed.reviewed_at}.
              </p>
            ) : (
              <div className="flex gap-2">
                <Button
                  type="button"
                  disabled={reviewMutation.isPending}
                  onClick={() => handleReview('accept')}
                >
                  Terima hipotesis
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  disabled={reviewMutation.isPending}
                  onClick={() => handleReview('reject')}
                >
                  Tolak hipotesis
                </Button>
              </div>
            )}
            {reviewMutation.error ? (
              <Alert variant="destructive">
                <AlertTitle>Tinjauan gagal</AlertTitle>
                <AlertDescription>
                  {errorMessage(
                    reviewMutation.error,
                    'Hipotesis tidak dapat ditinjau. Periksa bukti dan versi kebijakan.',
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
