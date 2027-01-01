'use client'

import { useMutation, useQuery } from '@tanstack/react-query'
import Link from 'next/link'
import { useState } from 'react'
import { PageHeader } from '@/components/shared/page-header'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card'
import { bffRequest } from '@/lib/api/bff-client'
import { quotaOverviewSchema, limitDecisionSchema } from './billing'

export function UsageLimits() {
  const [quantity, setQuantity] = useState('1')
  const overview = useQuery({
    queryKey: ['billing', 'quota'],
    queryFn: async () => quotaOverviewSchema.parse(await bffRequest('/bff/billing/quota')),
    gcTime: 0,
    retry: false,
  })
  const check = useMutation({
    mutationFn: async (count: number) =>
      limitDecisionSchema.parse(
        await bffRequest('/bff/billing/limits', {
          method: 'POST',
          headers: { 'Idempotency-Key': crypto.randomUUID() },
          body: { metric_code: 'AI_REQUEST', quantity: count },
        }),
      ),
  })
  const meter =
    check.data?.quota ?? overview.data?.quota.find((item) => item.metric_code === 'AI_REQUEST')
  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col gap-6 p-4 sm:p-6 lg:p-8">
      <PageHeader
        title="Pemakaian AI"
        description="Periksa kuota periode berjalan tanpa menjalankan AI atau mengurangi saldo."
        actions={
          <Button asChild variant="outline">
            <Link href="/billing">Lihat paket</Link>
          </Button>
        }
      />
      <Card>
        <CardHeader>
          <CardTitle>{overview.data?.plan?.name ?? 'Kuota permintaan'}</CardTitle>
        </CardHeader>
        <CardContent className="space-y-5">
          {overview.isError ? (
            <div role="alert">
              Kuota tidak dapat dimuat.{' '}
              <Button variant="outline" onClick={() => void overview.refetch()}>
                Coba lagi
              </Button>
            </div>
          ) : overview.isPending ? (
            <p>Memuat kuota…</p>
          ) : meter ? (
            <div>
              <p className="text-2xl font-semibold tabular-nums">
                {meter.used.toLocaleString('id-ID')} /{' '}
                {meter.limit?.toLocaleString('id-ID') ?? 'Tanpa batas'}
              </p>
              <p className="text-sm text-muted-foreground">
                Periode berakhir{' '}
                {new Date(meter.window_end).toLocaleDateString('id-ID', { dateStyle: 'long' })}
              </p>
            </div>
          ) : (
            <p>Belum ada kuota AI aktif.</p>
          )}
          <form
            className="flex flex-wrap items-end gap-3"
            onSubmit={(event) => {
              event.preventDefault()
              check.mutate(Number(quantity))
            }}
          >
            <div className="grid gap-2">
              <Label htmlFor="quantity">Jumlah permintaan</Label>
              <Input
                type="number"
                id="quantity"
                min={1}
                max={1000000000}
                required
                disabled={check.isPending}
                value={quantity}
                onChange={(event) => {
                  check.reset()
                  setQuantity(event.target.value)
                }}
              />
            </div>
            <Button disabled={check.isPending}>Periksa batas</Button>
          </form>
          {check.isError ? (
            <p role="alert">Pemeriksaan gagal. Silakan coba lagi.</p>
          ) : check.data ? (
            <div role="status" className="rounded-lg bg-muted p-4">
              {check.data.decision === 'ALLOWED'
                ? 'Kuota mencukupi.'
                : 'Permintaan ditolak. Periksa paket aktif dan sisa kuota.'}
              {check.data.plans.length > 0 && (
                <p>
                  Pilihan paket tersedia:{' '}
                  {check.data.plans.map((item) => item.plan.name).join(', ')}
                </p>
              )}
            </div>
          ) : null}
        </CardContent>
      </Card>
    </main>
  )
}
