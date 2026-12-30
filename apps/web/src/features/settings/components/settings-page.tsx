'use client'

import { requireAuth } from '@/lib/auth/route-guard'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import Link from 'next/link'
import { ArrowRight, Loader2, ShieldCheck } from 'lucide-react'
import { useQuery } from '@tanstack/react-query'
import { api } from '@oxii/api-client'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { SettingsHeader } from '@/features/settings-security/components/settings-header'
import { UploadCard } from '@/features/uploads/components/upload-card'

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
      <div className="flex min-h-screen flex-col bg-background">
        <SettingsHeader />
        <main className="flex flex-1 flex-col items-center justify-center py-12">
          <Loader2 className="size-6 animate-spin" aria-hidden="true" />
          <p className="mt-2 text-sm text-muted-foreground">Loading settings...</p>
        </main>
      </div>
    )
  }

  if (error || !config) {
    return (
      <div className="flex min-h-screen flex-col bg-background">
        <SettingsHeader />
        <main className="mx-auto w-full max-w-3xl p-6">
          <div className="rounded-xl border border-red-700/30 bg-red-50 p-6 dark:border-red-500/40 dark:bg-red-950/50">
            <p className="text-red-700 dark:text-red-300">
              {error instanceof Error ? error.message : 'Failed to load settings'}
            </p>
          </div>
        </main>
      </div>
    )
  }

  return (
    <div className="flex min-h-screen flex-col bg-background">
      <SettingsHeader />
      <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-5 px-4 py-8 sm:px-6">
        <Card>
          <CardHeader>
            <h1 className="type-page-heading">Settings</h1>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              <div>
                <p className="text-sm text-muted-foreground">Environment</p>
                <p className="font-medium">{config.environment}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Version</p>
                <p className="font-medium">{config.app_version}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">AI Provider</p>
                <p className="font-medium">{config.ai.provider}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">AI Model</p>
                <p className="font-medium">{config.ai.model}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Redis Status</p>
                <Badge
                  variant={config.checks.redis.status === 'ok' ? 'default' : 'destructive'}
                  className={
                    config.checks.redis.status === 'ok'
                      ? undefined
                      : 'border-red-700/30 bg-red-50 text-red-700 dark:border-red-500/40 dark:bg-red-950/60 dark:text-red-300'
                  }
                >
                  {config.checks.redis.status}
                </Badge>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Dispatch Provider</p>
                <p className="font-medium">{config.dispatch.provider}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <ShieldCheck className="size-5 text-primary" aria-hidden="true" />
              <CardTitle className="text-lg">Privacy & Consent Governance</CardTitle>
            </div>
            <CardDescription>
              Manage optional processing consents, revoke optional AI processing, and inspect
              append-only revocation records.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-3">
            <Button asChild size="sm" className="h-9 rounded-xl px-4">
              <Link href="/settings/privacy">
                Manage privacy consents
                <ArrowRight className="ml-1.5 size-4" aria-hidden="true" />
              </Link>
            </Button>
            <Button asChild variant="outline" size="sm" className="h-9 rounded-xl px-4">
              <Link href="/settings/consent/revoke">Revoke AI consent</Link>
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <h2 className="text-lg font-semibold">Akun</h2>
          </CardHeader>
          <CardContent>
            <Link
              href="/account/security"
              className="inline-flex min-h-11 items-center gap-2 rounded-lg font-medium text-primary underline-offset-4 hover:underline"
            >
              Keamanan akun
              <span className="text-sm font-normal text-muted-foreground">
                Sesi aktif dan penonaktifan akun
              </span>
            </Link>
          </CardContent>
        </Card>

        <div>
          <UploadCard />
        </div>
      </main>
    </div>
  )
}
