'use client'

import { useState } from 'react'
import { z } from 'zod'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'

const prices = z.array(
  z.object({
    sku: z.string(),
    name: z.string(),
    amount: z.number().int().nonnegative(),
    version: z.number().int().positive(),
  }),
)
const format = (amount: number) => 'Rp' + amount.toLocaleString('id-ID')
type Payload = Record<string, unknown>

export function PricePreview({
  catalog,
  result,
  send,
}: {
  catalog: Payload
  result: Payload
  send: (question: string) => void
}) {
  const rows = prices.safeParse(catalog.prices).data ?? []
  const [sku, setSku] = useState(String(result.sku ?? rows[0]?.sku ?? ''))
  const [percent, setPercent] = useState(String(result.percent ?? ''))
  const [cost, setCost] = useState(String(result.cost ?? ''))
  const item = rows.find((row) => row.sku === sku)
  const current =
    result.status === 'simulated' &&
    sku === result.sku &&
    percent === String(result.percent) &&
    cost === String(result.cost)
  const values =
    current &&
    typeof result.baseline_margin === 'number' &&
    typeof result.scenario_margin === 'number'
      ? [result.baseline_margin, result.scenario_margin]
      : []
  if (!item) return <p className="p-5">Belum ada harga aktif untuk disimulasikan.</p>
  return (
    <form
      className="space-y-5 p-5 text-sm"
      onSubmit={(e) => {
        e.preventDefault()
        send(
          'Simulasi harga SKU [' +
            item.sku +
            '] versi ' +
            item.version +
            ', perubahan ' +
            percent +
            '%, biaya per unit Rp' +
            cost,
        )
      }}
    >
      <h2 className="text-lg font-semibold">Simulasi harga</h2>
      <label className="block">
        Produk
        <select
          className="mt-2 block w-full rounded-md border p-2"
          value={sku}
          onChange={(e) => setSku(e.target.value)}
        >
          {rows.map((row) => (
            <option key={row.sku} value={row.sku}>
              {row.name} · {row.sku}
            </option>
          ))}
        </select>
      </label>
      <p>
        Harga acuan <strong>{format(item.amount)}</strong> · versi {item.version}
      </p>
      <label className="block">
        Perubahan harga (%)
        <Input
          required
          type="number"
          min={-100}
          max={100}
          value={percent}
          onChange={(e) => setPercent(e.target.value)}
        />
      </label>
      <label className="block">
        Biaya per unit (Rp)
        <Input
          required
          type="number"
          min={0}
          max={1000000000000}
          value={cost}
          onChange={(e) => setCost(e.target.value)}
        />
      </label>
      <Button type="submit">Hitung ulang</Button>
      {typeof result.message === 'string' && <p role="status">{result.message}</p>}
      {values.map((value, i) => (
        <div key={i}>
          <p>
            {i ? 'Margin skenario' : 'Margin awal'} · {format(value)}
          </p>
          <div
            className={value < 0 ? 'h-2 bg-destructive' : 'h-2 bg-brand-orange'}
            style={{ width: (Math.abs(value) * 100) / Math.max(1, ...values.map(Math.abs)) + '%' }}
          />
        </div>
      ))}
      <p className="text-xs text-muted-foreground">
        Perbandingan per unit. Volume penjualan dan biaya lainnya belum diperhitungkan. Harga aktif
        tidak berubah.
      </p>
    </form>
  )
}
