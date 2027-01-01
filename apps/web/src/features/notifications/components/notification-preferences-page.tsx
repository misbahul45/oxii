'use client'

import Link from 'next/link'
import { useRef, useState } from 'react'
import { toast } from 'sonner'

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { Skeleton } from '@/components/ui/skeleton'
import { Switch } from '@/components/ui/switch'

import { NotificationsApiError } from '../api/notifications.api'
import {
  useNotificationPreferences,
  useUpdateNotificationPreferencesMutation,
} from '../hooks/use-notifications'
import {
  formatCategoryLabel,
  formatChannelLabel,
  formatNotificationError,
} from '../lib/notification-format'
import type { NotificationCategory, NotificationChannel } from '../schemas/notifications.schema'
import { NotificationsNav } from './notifications-nav'

const CATEGORIES: NotificationCategory[] = [
  'approval_requests',
  'policy_changes',
  'security_alerts',
  'system_updates',
]

const CHANNELS: NotificationChannel[] = ['in_app', 'email']

function makeKey(category: NotificationCategory, channel: NotificationChannel): string {
  return `${category}:${channel}`
}

export function NotificationPreferencesPage() {
  const prefsQuery = useNotificationPreferences()
  const updateMutation = useUpdateNotificationPreferencesMutation()
  const [draftOverrides, setDraftOverrides] = useState<Record<string, boolean>>({})
  const [saveError, setSaveError] = useState<string | null>(null)
  const [savedMessage, setSavedMessage] = useState<string | null>(null)
  const retryKeyRef = useRef<{ fingerprint: string; key: string } | null>(null)

  const data = prefsQuery.data
  const itemMap = new Map(
    (data?.items ?? []).map((item) => [makeKey(item.category, item.channel), item.enabled]),
  )

  function getEnabled(category: NotificationCategory, channel: NotificationChannel): boolean {
    const key = makeKey(category, channel)
    if (Object.hasOwn(draftOverrides, key)) {
      return Boolean(draftOverrides[key])
    }
    return itemMap.get(key) ?? true
  }

  function handleToggle(
    category: NotificationCategory,
    channel: NotificationChannel,
    value: boolean,
  ) {
    if (updateMutation.isPending) return
    const key = makeKey(category, channel)
    setSavedMessage(null)
    setSaveError(null)
    retryKeyRef.current = null
    setDraftOverrides((prev) => ({ ...prev, [key]: value }))
  }

  function resolveRetryKey(fingerprint: string): string {
    if (retryKeyRef.current?.fingerprint === fingerprint) {
      return retryKeyRef.current.key
    }
    const key = crypto.randomUUID()
    retryKeyRef.current = { fingerprint, key }
    return key
  }

  async function handleSave() {
    if (!data) return
    setSaveError(null)
    setSavedMessage(null)
    const preferences = CATEGORIES.flatMap((category) =>
      CHANNELS.map((channel) => ({
        category,
        channel,
        enabled: getEnabled(category, channel),
      })),
    )
    const payload = {
      preferences,
      expected_version: data.version,
    }
    const idempotencyKey = resolveRetryKey(JSON.stringify(payload))
    try {
      await updateMutation.mutateAsync({
        input: payload,
        idempotencyKey,
      })
      retryKeyRef.current = null
      setDraftOverrides({})
      const message = 'Preferensi notifikasi tersimpan.'
      setSavedMessage(message)
      toast.success(message)
    } catch (error) {
      if (error instanceof NotificationsApiError && error.status === 409) {
        retryKeyRef.current = null
        await prefsQuery.refetch()
      }
      const message =
        error instanceof NotificationsApiError
          ? formatNotificationError(error.code, error.status)
          : 'Gagal menyimpan preferensi notifikasi.'
      setSaveError(message)
      toast.error(message)
    }
  }

  const criticalMutedCategories = (['security_alerts', 'approval_requests'] as const).filter(
    (category) => !getEnabled(category, 'in_app') && !getEnabled(category, 'email'),
  )

  return (
    <main className="mx-auto flex w-full max-w-6xl flex-col gap-6 px-4 py-6 sm:px-6">
      <header className="flex flex-col gap-2">
        <h1 className="type-page-heading text-foreground">Preferensi Notifikasi</h1>
        <p className="text-sm text-muted-foreground">
          Pilih kategori dan kanal pemberitahuan yang ingin Anda terima. Pengaturan berlaku khusus
          untuk akun Anda.
        </p>
      </header>

      <NotificationsNav />

      {prefsQuery.isLoading ? (
        <div role="status" aria-live="polite" className="flex flex-col gap-3">
          <Skeleton className="h-32 w-full" />
          <Skeleton className="h-32 w-full" />
        </div>
      ) : prefsQuery.isError ? (
        <Alert variant="destructive" role="alert">
          <AlertTitle>Gagal memuat preferensi</AlertTitle>
          <AlertDescription className="flex flex-col gap-3">
            <span>
              {prefsQuery.error instanceof NotificationsApiError
                ? formatNotificationError(prefsQuery.error.code, prefsQuery.error.status)
                : 'Layanan preferensi notifikasi tidak dapat dijangkau.'}
            </span>
            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => prefsQuery.refetch()}
              >
                Muat ulang
              </Button>
              {prefsQuery.error instanceof NotificationsApiError &&
              prefsQuery.error.status === 401 ? (
                <Button variant="default" size="sm" asChild>
                  <Link href="/login?next=%2Fnotifications%2Fpreferences">Masuk kembali</Link>
                </Button>
              ) : null}
            </div>
          </AlertDescription>
        </Alert>
      ) : (
        <Card>
          <CardHeader>
            <h2 className="text-lg leading-none font-semibold tracking-tight">
              Kategori dan kanal tersedia
            </h2>
            <CardDescription>
              Hanya kategori yang aktif yang akan dikirimkan ke kanal terpilih.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-5">
            {CATEGORIES.map((category) => (
              <div
                key={category}
                className="flex flex-col gap-3 border-b border-border pb-4 last:border-b-0 last:pb-0"
              >
                <h3 className="text-sm font-semibold text-foreground">
                  {formatCategoryLabel(category)}
                </h3>
                <div className="grid gap-3 sm:grid-cols-2">
                  {CHANNELS.map((channel) => {
                    const inputId = `pref-${category}-${channel}`
                    const checked = getEnabled(category, channel)
                    return (
                      <div
                        key={channel}
                        className="flex min-h-11 items-center justify-between gap-4 rounded-md border border-border px-3 py-2"
                      >
                        <Label htmlFor={inputId} className="cursor-pointer text-sm">
                          {formatChannelLabel(channel)}
                        </Label>
                        <Switch
                          id={inputId}
                          aria-label={`${formatCategoryLabel(category)} — ${formatChannelLabel(channel)}`}
                          checked={checked}
                          disabled={updateMutation.isPending}
                          onCheckedChange={(value) => handleToggle(category, channel, value)}
                        />
                      </div>
                    )
                  })}
                </div>
              </div>
            ))}

            {criticalMutedCategories.length > 0 ? (
              <Alert variant="destructive" role="alert">
                <AlertTitle>Peringatan notifikasi penting dimatikan</AlertTitle>
                <AlertDescription>
                  Semua kanal dinonaktifkan untuk:{' '}
                  {criticalMutedCategories.map((cat) => formatCategoryLabel(cat)).join(', ')}. Anda
                  dapat melewatkan peringatan keamanan atau persetujuan berisiko tinggi.
                </AlertDescription>
              </Alert>
            ) : null}

            {saveError ? (
              <Alert variant="destructive" role="alert">
                <AlertTitle>Gagal menyimpan preferensi</AlertTitle>
                <AlertDescription>{saveError}</AlertDescription>
              </Alert>
            ) : null}

            {savedMessage ? (
              <Alert role="status" aria-live="polite">
                <AlertTitle>Berhasil disimpan</AlertTitle>
                <AlertDescription>{savedMessage}</AlertDescription>
              </Alert>
            ) : null}

            <div className="flex items-center gap-3 pt-1">
              <Button type="button" onClick={handleSave} disabled={updateMutation.isPending}>
                {updateMutation.isPending ? 'Menyimpan...' : 'Simpan Preferensi'}
              </Button>
            </div>
          </CardContent>
        </Card>
      )}
    </main>
  )
}
