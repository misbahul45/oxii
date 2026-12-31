'use client'

import { useState } from 'react'
import { z } from 'zod'
import { Button } from '@/components/ui/button'
import type { Run } from '../run'

const schema = z.array(
  z.object({
    action_id: z.uuid(),
    version: z.number().int(),
    sku: z.string(),
    reason: z.string(),
    original_amount: z.number().int(),
    amount: z.number().int(),
  }),
)
type Card = z.infer<typeof schema>[number]

function Approval({ item, run }: { item: Card; run: Run }) {
  const [state, setState] = useState(run.decisions?.[item.action_id]?.status ?? 'pending')
  async function approve() {
    setState('saving')
    try {
      const response = await fetch('/bff/copilot/runs', {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ run_id: run.id, approve_action: item.action_id }),
      })
      if (!response.ok) throw new Error()
      const { data } = await response.json()
      if (
        data.status !== 'approved' ||
        data.action_id !== item.action_id ||
        data.proposal_version !== item.version
      )
        throw new Error()
      setState('approved')
    } catch {
      setState('error')
    }
  }
  return (
    <section className="space-y-2 rounded-xl border p-4 text-sm">
      <strong>
        {item.sku} · Usulan versi {item.version}
      </strong>
      <p>
        Rp{item.original_amount.toLocaleString('id-ID')} → Rp{item.amount.toLocaleString('id-ID')}
      </p>
      <p>{item.reason}</p>
      {state === 'executed' ? (
        <p role="status">Perubahan harga selesai. Bukti eksekusi telah diverifikasi.</p>
      ) : state === 'approved' ? (
        <p role="status">Persetujuan tercatat. Status eksekusi perlu diperiksa terpisah.</p>
      ) : state === 'error' ? (
        <p role="alert">Persetujuan belum terverifikasi. Muat ulang dan tinjau usulan terbaru.</p>
      ) : state === 'pending' ? (
        <Button variant="outline" onClick={() => setState('review')}>
          Tinjau persetujuan
        </Button>
      ) : (
        <div className="flex flex-wrap gap-2">
          <Button disabled={state === 'saving'} onClick={approve}>
            Ya, setujui harga ini
          </Button>
          <Button
            disabled={state === 'saving'}
            variant="outline"
            onClick={() => setState('pending')}
          >
            Batal
          </Button>
        </div>
      )}
    </section>
  )
}

export function ApprovalCards({ run }: { run: Run }) {
  const items = schema.safeParse(
    run.events.find((e) => e.kind === 'approval.requested')?.payload.items,
  )
  if (!items.success || run.status !== 'completed') return null
  return items.data.map((item) => <Approval key={item.action_id} item={item} run={run} />)
}
