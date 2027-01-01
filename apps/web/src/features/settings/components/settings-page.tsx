'use client'

import { requireAuth } from '@/lib/auth/route-guard'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import Link from 'next/link'
import { ArrowRight, Loader2, ShieldCheck } from 'lucide-react'
import { useQuery } from '@tanstack/react-query'
import { api } from '@oxii/api-client'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader } from '@/components/ui/card'
import { SettingsHeader } from '@/features/settings-security/components/settings-header'
import { UploadCard } from '@/features/uploads/components/upload-card'

function formatEnvironmentLabel(value: string): string {
  switch (value.trim().toLowerCase()) {
    case 'development':
      return 'Pengembangan'
    case 'production':
      return 'Produksi'
    case 'preview':
      return 'Pratinjau'
    case 'test':
      return 'Pengujian'
    default:
      return value
  }
}

function formatDispatchProviderLabel(value: string): string {
  switch (value.trim().toLowerCase()) {
    case 'local_test':
      return 'Pengujian lokal'
    case 'qstash':
      return 'QStash'
    default:
      return value
  }
}

function formatRedisStatusLabel(value: string): string {
  return value.trim().toLowerCase() === 'ok' ? 'Normal' : 'Terganggu'
}

export default function SettingsPage() {
  const router = useRouter()

  useEffect(() => {
    requireAuth().catch(() => router.replace('/login'))
  }, [router])

  const {
    data: config,
    isLoading,
    error,
  } = useQuery({
    queryKey: ['system-status'],
    queryFn: ({ signal }) => api.getSystemStatus({ signal }),
  })

  if (isLoading) {
    return (
      <div className="oxii-shell flex min-h-screen flex-col bg-background">
        <SettingsHeader />
        <main className="flex flex-1 flex-col items-center justify-center py-12">
          <Loader2 className="size-6 animate-spin text-muted-foreground" aria-hidden="true" />
          <p className="mt-2 text-sm text-muted-foreground">Memuat pengaturan…</p>
        </main>
      </div>
    )
  }

  if (error || !config) {
    return (
      <div className="oxii-shell flex min-h-screen flex-col bg-background">
        <SettingsHeader />
        <main className="mx-auto w-full max-w-3xl p-6">
          <div
            role="alert"
            className="rounded-lg bg-red-50 px-5 py-4 text-sm text-red-900 dark:bg-red-950/50 dark:text-red-100"
          >
            {error instanceof Error ? error.message : 'Gagal memuat pengaturan.'}
          </div>
        </main>
      </div>
    )
  }

  const redisOk = config.checks.redis.status === 'ok'

  return (
    <div className="oxii-shell flex min-h-screen flex-col bg-background">
      <SettingsHeader />
      <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-5 px-4 py-8 sm:px-6">
        <Card>
          <CardHeader>
            <h1 className="type-page-heading">Pengaturan</h1>
            <CardDescription>Informasi lingkungan aktif dan layanan sistem.</CardDescription>
          </CardHeader>
          <CardContent>
            <dl className="grid grid-cols-1 gap-x-6 gap-y-4 border-t border-border pt-4 sm:grid-cols-2 lg:grid-cols-3">
              <div>
                <dt className="text-xs text-muted-foreground">Lingkungan</dt>
                <dd className="mt-0.5 font-medium text-foreground">
                  {formatEnvironmentLabel(config.environment)}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-muted-foreground">Versi</dt>
                <dd className="mt-0.5 font-mono text-sm font-medium text-foreground tabular-nums">
                  {config.app_version}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-muted-foreground">Penyedia AI</dt>
                <dd className="mt-0.5 font-medium text-foreground">{config.ai.provider}</dd>
              </div>
              <div>
                <dt className="text-xs text-muted-foreground">Model AI</dt>
                <dd className="mt-0.5 font-medium text-foreground">{config.ai.model}</dd>
              </div>
              <div>
                <dt className="text-xs text-muted-foreground">Status Redis</dt>
                <dd className="mt-0.5 inline-flex items-center gap-1.5 font-medium text-foreground">
                  <span
                    aria-hidden="true"
                    className={
                      redisOk
                        ? 'size-2 rounded-full bg-emerald-600 dark:bg-emerald-400'
                        : 'size-2 rounded-full bg-red-600 dark:bg-red-400'
                    }
                  />
                  {formatRedisStatusLabel(config.checks.redis.status)}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-muted-foreground">Penyedia antrean</dt>
                <dd className="mt-0.5 font-medium text-foreground">
                  {formatDispatchProviderLabel(config.dispatch.provider)}
                </dd>
              </div>
            </dl>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <ShieldCheck className="size-5 text-primary" aria-hidden="true" />
              <h2 className="text-lg leading-none font-semibold tracking-tight">
                Privasi & Persetujuan Data
              </h2>
            </div>
            <CardDescription>
              Kelola izin pemrosesan data opsional, cabut izin pemrosesan AI opsional, dan periksa
              catatan audit pencabutan.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-3">
            <Button asChild size="sm" className="h-9 rounded-lg px-4">
              <Link href="/settings/privacy">
                Kelola persetujuan privasi
                <ArrowRight className="ml-1.5 size-4" aria-hidden="true" />
              </Link>
            </Button>
            <Button asChild variant="outline" size="sm" className="h-9 rounded-lg px-4">
              <Link href="/settings/consent/revoke">Cabut izin AI</Link>
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <h2 className="text-lg leading-none font-semibold tracking-tight">Akun</h2>
          </CardHeader>
          <CardContent>
            <Link
              href="/account/security"
              className="inline-flex min-h-10 items-center gap-2 rounded-lg text-sm font-medium text-foreground underline decoration-primary decoration-2 underline-offset-4 hover:text-foreground/80"
            >
              Keamanan akun
            </Link>
          </CardContent>
        </Card>

        <UploadCard />
      </main>
    </div>
  )
}
