'use client'

import { ArrowDown, ArrowUp, Loader2 } from 'lucide-react'
import { useState } from 'react'

import { ErrorState } from '@/components/shared/error-state'
import { PageHeader } from '@/components/shared/page-header'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/label'

import { useCurrentWorkspace } from '@/features/workspace/hooks/use-workspace'

import {
  usePreferences,
  useResetPreferences,
  useSavePreferences,
} from '../hooks/use-personalization'
import {
  type PersonalizationPreferences,
  personalizationSaveBodySchema,
  type PersonalizationCard,
} from '../schemas/personalization.schema'

const CARD_LABELS: Record<PersonalizationCard, string> = {
  overview: 'Ringkasan',
  sales: 'Penjualan',
  inventory: 'Inventaris',
  finance: 'Keuangan',
  proactive: 'Kecerdasan Proaktif',
  learning: 'Pembelajaran',
}

function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof Error && error.message.trim().length > 0) return error.message
  return fallback
}

export function PersonalizationPage() {
  const workspaceQuery = useCurrentWorkspace()
  const workspaceSlug = workspaceQuery.data?.workspace_slug
  const preferencesQuery = usePreferences(workspaceSlug)
  if (workspaceQuery.isLoading || preferencesQuery.isLoading) {
    return (
      <main className="flex flex-1 flex-col items-center justify-center py-12">
        <Loader2 className="size-6 animate-spin text-primary" aria-hidden="true" />
        <p role="status">Memuat preferensi…</p>
      </main>
    )
  }

  if (workspaceQuery.error || !workspaceSlug) {
    return (
      <main className="flex-1 p-6">
        <div className="mx-auto max-w-3xl">
          <ErrorState
            title="Bisnis belum dapat dimuat"
            description={errorMessage(
              workspaceQuery.error,
              'Muat ulang data bisnis dari sesi Anda.',
            )}
            onRetry={() => workspaceQuery.refetch()}
            retryLabel="Coba lagi"
          />
        </div>
      </main>
    )
  }

  if (preferencesQuery.error || !preferencesQuery.data) {
    return (
      <main className="flex-1 p-6">
        <div className="mx-auto max-w-3xl">
          <ErrorState
            title="Preferensi tidak dapat dimuat"
            description={errorMessage(preferencesQuery.error, 'Coba muat ulang preferensi.')}
            onRetry={() => preferencesQuery.refetch()}
          />
        </div>
      </main>
    )
  }

  const preferences = preferencesQuery.data
  return (
    <PreferencesForm
      key={JSON.stringify([workspaceSlug, preferences.user_id, preferences.version])}
      workspaceSlug={workspaceSlug}
      businessName={workspaceQuery.data?.name ?? workspaceSlug}
      preferences={preferences}
    />
  )
}

function PreferencesForm({
  workspaceSlug,
  businessName,
  preferences,
}: {
  workspaceSlug: string
  businessName: string
  preferences: PersonalizationPreferences
}) {
  const saveMutation = useSavePreferences()
  const resetMutation = useResetPreferences()
  const [order, setOrder] = useState<PersonalizationCard[]>(preferences.card_order)
  const [density, setDensity] = useState(preferences.density)
  const [formError, setFormError] = useState<string | null>(null)
  const [confirmingReset, setConfirmingReset] = useState(false)

  function move(index: number, delta: number) {
    setOrder((current) => {
      const target = index + delta
      if (target < 0 || target >= current.length) return current
      const next = [...current]
      const [item] = next.splice(index, 1)
      next.splice(target, 0, item as PersonalizationCard)
      return next
    })
  }

  function handleSave() {
    setFormError(null)
    const parsed = personalizationSaveBodySchema.safeParse({
      workspace_slug: workspaceSlug,
      card_order: order,
      density,
    })
    if (!parsed.success) {
      setFormError(parsed.error.issues[0]?.message ?? 'Preferensi tidak valid.')
      return
    }
    saveMutation.mutate(
      { body: parsed.data, idempotencyKey: crypto.randomUUID() },
      {
        onError: (error) =>
          setFormError(errorMessage(error, 'Preferensi tidak dapat disimpan. Coba lagi.')),
      },
    )
  }

  function handleReset() {
    resetMutation.mutate({
      body: { workspace_slug: workspaceSlug, expected_version: preferences.version },
      idempotencyKey: crypto.randomUUID(),
    })
  }

  return (
    <main className="flex flex-1 flex-col gap-6 p-6">
      <PageHeader
        title="Personalisasi"
        description={`Urutan kartu dan kepadatan tampilan untuk ${businessName}. Preferensi hanya berlaku bagi pengguna ini dan tidak mengubah data usaha.`}
      />

      <Card>
        <CardHeader>
          <CardTitle>Urutan kartu dasbor</CardTitle>
          <CardDescription>
            Gunakan tombol naik dan turun untuk menyusun ulang. Urutan tersimpan berlaku setelah
            halaman dimuat ulang.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          {formError ? (
            <Alert variant="destructive">
              <AlertTitle>Preferensi tidak valid</AlertTitle>
              <AlertDescription>{formError}</AlertDescription>
            </Alert>
          ) : null}
          <ol className="flex flex-col gap-2">
            {order.map((card, index) => (
              <li
                key={card}
                className="flex items-center justify-between gap-2 rounded-md border p-3"
              >
                <span className="font-medium">{CARD_LABELS[card]}</span>
                <div className="flex gap-2">
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    aria-label={`Naikkan ${card}`}
                    disabled={index === 0}
                    onClick={() => move(index, -1)}
                  >
                    <ArrowUp aria-hidden="true" />
                    Naikkan {card}
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    aria-label={`Turunkan ${card}`}
                    disabled={index === order.length - 1}
                    onClick={() => move(index, 1)}
                  >
                    <ArrowDown aria-hidden="true" />
                    Turunkan {card}
                  </Button>
                </div>
              </li>
            ))}
          </ol>
          <div className="flex flex-col gap-1.5 sm:max-w-xs">
            <Label htmlFor="personalization-density">Kepadatan informasi</Label>
            <select
              id="personalization-density"
              className="rounded-md border bg-background px-3 py-2 text-sm"
              value={density}
              onChange={(event) => setDensity(event.target.value as 'comfortable' | 'compact')}
            >
              <option value="comfortable">Nyaman</option>
              <option value="compact">Ringkas</option>
            </select>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button type="button" disabled={saveMutation.isPending} onClick={handleSave}>
              {saveMutation.isPending ? 'Menyimpan…' : 'Simpan preferensi'}
            </Button>
            {confirmingReset ? (
              <>
                <Button
                  type="button"
                  variant="destructive"
                  disabled={resetMutation.isPending}
                  onClick={handleReset}
                >
                  Ya, atur ulang
                </Button>
                <Button type="button" variant="outline" onClick={() => setConfirmingReset(false)}>
                  Batal
                </Button>
              </>
            ) : (
              <Button type="button" variant="outline" onClick={() => setConfirmingReset(true)}>
                Atur ulang
              </Button>
            )}
          </div>
          <p className="text-xs text-muted-foreground">
            Mengatur ulang hanya memulihkan urutan kartu dan kepadatan bawaan versi{' '}
            {preferences?.version ?? 1}. Data usaha dan preferensi pengguna lain tidak berubah.
          </p>
        </CardContent>
      </Card>
    </main>
  )
}
