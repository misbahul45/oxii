'use client'

import { requireAuth } from '@/lib/auth/route-guard'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { api } from '@oxii/api-client'
import { useQuery } from '@tanstack/react-query'
import { Loader2 } from 'lucide-react'
import { Badge } from '@/components/ui/badge'

export default function SettingsPage() {
  const router = useRouter()

  // Check authentication on client mount
  useEffect(() => {
    requireAuth().catch(() => router.replace('/login'))
  }, [router])

  const { data: config, isLoading, error } = useQuery({
    queryKey: ['system-status'],
    queryFn: ({ signal }) => api.getSystemStatus({ signal }),
  })

  if (isLoading) {
    return (
      <main className="flex-1 flex flex-col items-center justify-center py-12">
        <Loader2 className="animate-spin size-6" aria-hidden="true" />
        <p>Loading settings...</p>
      </main>
    )
  }

  if (error || !config) {
    return (
      <main className="p-6 bg-red-50 border border-red-200 rounded-md">
        <p className="text-red-600">{error instanceof Error ? error.message : 'Failed to load settings'}</p>
      </main>
    )
  }

  return (
    <main className="flex-1 p-6">
      <div className="mx-auto max-w-3xl">
        <Card>
          <CardHeader>
            <CardTitle>Settings</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {/* Environment */}
              <div>
                <p className="text-sm text-muted-foreground">Environment</p>
                <p className="font-medium">{config.environment}</p>
              </div>

              {/* Version */}
              <div>
                <p className="text-sm text-muted-foreground">Version</p>
                <p className="font-medium">{config.app_version}</p>
              </div>

              {/* AI Provider */}
              <div>
                <p className="text-sm text-muted-foreground">AI Provider</p>
                <p className="font-medium">{config.ai.provider}</p>
              </div>

              {/* AI Model */}
              <div>
                <p className="text-sm text-muted-foreground">AI Model</p>
                <p className="font-medium">{config.ai.model}</p>
              </div>

              {/* Redis Status */}
              <div>
                <p className="text-sm text-muted-foreground">Redis Status</p>
                <Badge
                  variant={
                    config.checks.redis.status === 'ok' ? 'default' : 'destructive'
                  }
                >
                  {config.checks.redis.status}
                </Badge>
              </div>

              {/* Dispatch Provider */}
              <div>
                <p className="text-sm text-muted-foreground">Dispatch Provider</p>
                <p className="font-medium">{config.dispatch.provider}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </main>
  )
}
