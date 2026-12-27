'use client'

import { requireAuth } from '@/lib/auth/route-guard'
import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { useState } from 'react'
import { bffRequest } from '@/lib/api/bff-client'
import { Toaster as Sonner } from '@/components/ui/sonner'

export default function SettingsPage() {
  const router = useRouter()

  // Check authentication on client mount
  useEffect(() => {
    requireAuth().catch(() => router.replace('/login'))
  }, [router])

  const [config, setConfig] = useState({
    environment: '—',
    version: '—',
    ai_provider: '—',
    ai_model: '—',
    redis_status: '—',
    dispatch_provider: '—',
  })
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    fetchConfig()
  }, [])

  async function fetchConfig() {
    setIsLoading(true)
    try {
      const response = await bffRequest<{
        environment: string
        version: string
        ai_provider: string
        ai_model: string
        redis_status: string
        dispatch_provider: string
      }>('/api/v1/system/status')
      setConfig(response)
      setIsLoading(false)
    } catch (err: any) {
      setError(err instanceof Error ? err.message : 'Failed to load settings')
      setIsLoading(false)
      Sonner.error(err instanceof Error ? err.message : 'Failed to load settings')
    }
  }

  if (isLoading) {
    return (
      <main className="flex-1 flex flex-col items-center justify-center py-12">
        <Loader2 className="animate-spin size-6" aria-hidden="true" />
        <p>Loading settings...</p>
      </main>
    )
  }

  if (error) {
    return (
      <main className="p-6 bg-red-50 border border-red-200 rounded-md">
        <p className="text-red-600">{error}</p>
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
                <p className="font-medium">{config.version}</p>
              </div>

              {/* AI Provider */}
              <div>
                <p className="text-sm text-muted-foreground">AI Provider</p>
                <p className="font-medium">{config.ai_provider}</p>
              </div>

              {/* AI Model */}
              <div>
                <p className="text-sm text-muted-foreground">AI Model</p>
                <p className="font-medium">{config.ai_model}</p>
              </div>

              {/* Redis Status */}
              <div>
                <p className="text-sm text-muted-foreground">Redis Status</p>
                <Badge
                  variant={
                    config.redis_status === 'ok' ? 'default' : 'destructive'
                  }
                >
                  {config.redis_status}
                </Badge>
              </div>

              {/* Dispatch Provider */}
              <div>
                <p className="text-sm text-muted-foreground">Dispatch Provider</p>
                <p className="font-medium">{config.dispatch_provider}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </main>
  )
}