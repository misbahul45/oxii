'use client'

import { useEffect, useRef, useState } from 'react'
import { type Feedback, type HistoryData, type Run } from '../run'
import { consumeEvents } from '../stream'

const endpoint = '/bff/copilot/runs'

export function useConversation(initial: HistoryData) {
  const [runs, setRuns] = useState(initial.runs)
  const [metadata, setMetadata] = useState(initial.metadata)
  const [active, setActive] = useState(
    initial.runs.findLast((r) => !initial.metadata[r.conversation_id]?.archived)?.conversation_id ??
      '',
  )
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const flight = useRef<AbortController | null>(null)
  const pending = runs.some((r) => r.status === 'running')
  useEffect(() => () => flight.current?.abort(), [])
  useEffect(() => {
    if (!pending || busy) return
    const controller = new AbortController()
    let attempts = 0
    const timer = window.setInterval(async () => {
      if (++attempts > 40) {
        clearInterval(timer)
        setError('Koneksi terhenti. Muat ulang untuk memeriksa hasil.')
        return
      }
      try {
        const response = await fetch(endpoint, { signal: controller.signal, cache: 'no-store' })
        if (!response.ok) throw new Error()
        const data: HistoryData = (await response.json()).data
        if (!controller.signal.aborted) setRuns(data.runs)
      } catch {
        if (!controller.signal.aborted) setError('Riwayat belum dapat diperbarui.')
      }
    }, 2500)
    return () => {
      clearInterval(timer)
      controller.abort()
    }
  }, [pending, busy])

  async function send(value: string, revision_of?: string) {
    const question = value.trim()
    if (!question || flight.current) return
    const id = crypto.randomUUID()
    const conversation_id = active || crypto.randomUUID()
    const controller = new AbortController()
    flight.current = controller
    setBusy(true)
    setError('')
    setActive(conversation_id)
    const run: Run = {
      id,
      conversation_id,
      question,
      revision_of,
      created_at: new Date().toISOString(),
      status: 'running',
      events: [],
    }
    setRuns((current) => [...current, run])
    try {
      const response = await fetch(endpoint, {
        method: 'POST',
        signal: controller.signal,
        headers: { 'Content-Type': 'application/json', 'Idempotency-Key': id },
        body: JSON.stringify({ conversation_id, question, revision_of }),
      })
      if (response.status === 403) throw new Error('Periksa akses bisnis dan izin pemrosesan AI.')
      await consumeEvents(response, (event) => {
        if (event.run_id !== id) throw new Error('Identitas proses tidak sesuai.')
        setRuns((current) =>
          current.map((item) =>
            item.id !== id
              ? item
              : {
                  ...item,
                  events: [...item.events, event],
                  status: event.kind.startsWith('run.')
                    ? event.kind.slice(4).replace('started', 'running')
                    : item.status,
                },
          ),
        )
      })
    } catch (cause) {
      const stopped = controller.signal.aborted
      setError(
        stopped
          ? 'Jawaban dihentikan.'
          : cause instanceof Error && cause.message.startsWith('Periksa')
            ? cause.message
            : 'Koneksi ke Copilot terputus.',
      )
      setRuns((current) =>
        current.map((item) =>
          item.id === id
            ? { ...item, status: stopped ? 'cancelled' : item.events.length ? 'running' : 'failed' }
            : item,
        ),
      )
    } finally {
      flight.current = null
      setBusy(false)
    }
  }

  async function rate(run_id: string, feedback: Feedback | null) {
    const response = await fetch(endpoint, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ run_id, feedback }),
    })
    if (!response.ok) throw new Error('Masukan belum disimpan.')
    setRuns((current) => current.map((run) => (run.id === run_id ? { ...run, feedback } : run)))
  }
  async function change(id: string, title: string, archived: boolean) {
    const response = await fetch(endpoint, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ conversation_id: id, title, archived }),
    })
    if (!response.ok) throw new Error('Perubahan belum disimpan.')
    setMetadata((current) => ({ ...current, [id]: { title, archived } }))
    if (archived && id === active) setActive('')
  }
  return {
    runs,
    metadata,
    active,
    setActive,
    busy,
    error,
    send,
    change,
    rate,
    stop: () => flight.current?.abort(),
  }
}
