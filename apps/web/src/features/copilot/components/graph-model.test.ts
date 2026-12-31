import { describe, expect, it } from 'vitest'

import type { Run, RunEvent } from '../run'
import { buildExecutionGraph, graphStructureKey } from './graph-model'

function event(
  seq: number,
  kind: string,
  payload: Record<string, unknown> = {},
  at = `2026-01-01T00:00:${String(seq).padStart(2, '0')}.000Z`,
  run_id = 'run-1',
): RunEvent {
  return { version: 1, seq, kind, payload, at, run_id }
}

function run(events: RunEvent[]): Run {
  return {
    id: 'run-1',
    conversation_id: 'conversation-1',
    question: 'Apa omzet hari ini?',
    created_at: '2026-01-01T00:00:00.000Z',
    status: 'running',
    events,
  }
}

describe('buildExecutionGraph', () => {
  it('folds real activity lifecycles and connects the assistant to the real terminal event', () => {
    const model = buildExecutionGraph(
      run([
        event(1, 'run.started', { question: 'Apa omzet hari ini?' }),
        event(2, 'tool.started', { id: 'facts', label: 'Periksa data usaha' }),
        event(3, 'assistant.text.delta', { text: 'token yang tidak menjadi node' }),
        event(4, 'tool.completed', {
          id: 'facts',
          revenue: 125000,
          sources: [{ quote: 'rahasia' }],
        }),
        event(5, 'assistant.message.started', { mode: 'local' }),
        event(6, 'run.completed'),
      ]),
    )

    expect(model.status).toBe('completed')
    expect(model.nodes).toHaveLength(4)
    expect(model.nodes.map((node) => node.label)).toEqual([
      'Apa omzet hari ini?',
      'Periksa data usaha',
      'Menyusun jawaban',
      'Selesai',
    ])
    const tool = model.nodes.find((node) => node.kind === 'tool')
    expect(tool).toMatchObject({ status: 'completed', durationMs: 2000 })
    expect(tool?.details).toEqual({ revenue: '125000' })
    expect(JSON.stringify(model)).not.toContain('token yang tidak menjadi node')
    expect(JSON.stringify(model)).not.toContain('rahasia')

    const assistant = model.nodes.find((node) => node.kind === 'assistant')
    const terminal = model.nodes.find((node) => node.eventKind === 'run.completed')
    expect(assistant).toBeDefined()
    expect(terminal).toBeDefined()
    expect(model.edges).toHaveLength(3)
    expect(model.edges.at(-1)).toMatchObject({ source: assistant?.id, target: terminal?.id })
  })

  it('uses parent_id for agents and workers and only creates the terminal event that occurred', () => {
    const model = buildExecutionGraph(
      run([
        event(1, 'run.started'),
        event(2, 'agent.started', { id: 'agent-1', label: 'Analisis' }),
        event(3, 'worker.started', {
          id: 'worker-1',
          label: 'Pekerjaan',
          parent_id: 'agent-1',
        }),
        event(4, 'worker.completed', { id: 'worker-1' }),
        event(5, 'agent.completed', { id: 'agent-1' }),
        event(6, 'run.failed', { message: 'Jawaban terhenti.' }),
      ]),
    )

    const root = model.nodes.find((node) => node.eventKind === 'run.started')
    const agent = model.nodes.find((node) => node.kind === 'agent')
    const worker = model.nodes.find((node) => node.kind === 'worker')
    expect(model.nodes).toHaveLength(4)
    expect(model.edges).toEqual(
      expect.arrayContaining([
        expect.objectContaining({ source: root?.id, target: agent?.id }),
        expect.objectContaining({ source: agent?.id, target: worker?.id }),
      ]),
    )
    expect(model.nodes.some((node) => node.eventKind === 'run.completed')).toBe(false)
    expect(model.nodes.at(-1)).toMatchObject({ eventKind: 'run.failed', label: 'Gagal' })
    expect(model.nodes.at(-1)?.details).toEqual({ message: 'Jawaban terhenti.' })
  })

  it('keeps the graph structure stable when token deltas arrive', () => {
    const initial = run([
      event(1, 'run.started'),
      event(2, 'tool.started', { id: 'facts', label: 'Periksa data' }),
      event(3, 'assistant.message.started'),
    ])
    const before = buildExecutionGraph(initial)
    const after = buildExecutionGraph(
      run([
        ...initial.events,
        event(4, 'assistant.text.delta', { text: 'a' }),
        event(5, 'assistant.text.delta', { text: 'b' }),
      ]),
    )

    expect(graphStructureKey(after)).toBe(graphStructureKey(before))
    expect(after.nodes.map((node) => node.id)).toEqual(before.nodes.map((node) => node.id))
    expect(after.edges).toEqual(before.edges)
  })

  it('uses the contiguous projection for this run and ignores foreign or gapped events', () => {
    const model = buildExecutionGraph(
      run([
        event(1, 'run.started'),
        event(2, 'tool.started', { id: 'foreign', label: 'Asing' }, undefined, 'other-run'),
        event(4, 'tool.started', { id: 'gap', label: 'Lompat' }),
      ]),
    )

    expect(model.nodes).toHaveLength(1)
    expect(model.edges).toEqual([])
  })
})

it('closes unfinished activities with the failed run and preserves completed siblings', () => {
  const model = buildExecutionGraph(
    run([
      event(1, 'run.started'),
      event(2, 'worker.started', { id: 'sales' }),
      event(3, 'worker.started', { id: 'prices' }),
      event(4, 'worker.completed', { id: 'prices' }),
      event(5, 'run.failed'),
    ]),
  )
  expect(model.nodes.filter((n) => n.kind === 'worker').map((n) => n.status)).toEqual([
    'failed',
    'completed',
  ])
  expect(model.edges.every((e) => !e.active)).toBe(true)
})

it('joins completed evidence branches before composing the answer', () => {
  const model = buildExecutionGraph(
    run([
      event(1, 'run.started'),
      event(2, 'tool.completed', { id: 'facts' }),
      event(3, 'tool.completed', { id: 'catalog' }),
      event(4, 'assistant.message.started', { parent_ids: ['facts', 'catalog', 'missing'] }),
    ]),
  )
  const target = model.nodes.at(-1)?.id
  expect(model.edges.filter((e) => e.target === target).map((e) => e.source)).toEqual([
    'facts',
    'catalog',
  ])
})
