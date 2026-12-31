import { project, type Run, type RunEvent } from '../run'

export type ExecutionNodeKind = 'run' | 'tool' | 'agent' | 'worker' | 'assistant'
export type ExecutionNodeStatus = 'running' | 'completed' | 'failed' | 'cancelled'

export type ExecutionNode = {
  id: string
  kind: ExecutionNodeKind
  eventKind: string
  label: string
  status: ExecutionNodeStatus
  details: Record<string, string>
  parentId?: string
  startedAt?: string
  completedAt?: string
  durationMs?: number
}

export type ExecutionEdge = {
  id: string
  source: string
  target: string
  active: boolean
}

export type ExecutionGraphModel = {
  status: string
  nodes: ExecutionNode[]
  edges: ExecutionEdge[]
}

export type RunProjection = ReturnType<typeof project>

type ActivityKind = 'tool' | 'agent' | 'worker'
type ActivityPhase = 'started' | 'completed'
type NodeRecord = {
  node: ExecutionNode
  inputs?: string[]
  parentPayloadId?: string
  parentNodeId?: string
}

const activityEvents: Record<string, { kind: ActivityKind; phase: ActivityPhase }> = {
  'tool.started': { kind: 'tool', phase: 'started' },
  'tool.completed': { kind: 'tool', phase: 'completed' },
  'agent.started': { kind: 'agent', phase: 'started' },
  'agent.completed': { kind: 'agent', phase: 'completed' },
  'worker.started': { kind: 'worker', phase: 'started' },
  'worker.completed': { kind: 'worker', phase: 'completed' },
}

const terminalEvents: Record<string, ExecutionNodeStatus> = {
  'run.completed': 'completed',
  'run.failed': 'failed',
  'run.cancelled': 'cancelled',
}

const eventLabels: Record<string, string> = {
  'run.started': 'Permintaan diterima',
  'run.completed': 'Selesai',
  'run.failed': 'Gagal',
  'run.cancelled': 'Dihentikan',
  'assistant.message.started': 'Menyusun jawaban',
  'tool.started': 'Alat',
  'tool.completed': 'Alat',
  'agent.started': 'Agen',
  'agent.completed': 'Agen',
  'worker.started': 'Pekerja',
  'worker.completed': 'Pekerja',
}

const safeDetailKeys = new Set([
  'basis',
  'count',
  'currency',
  'day',
  'limit',
  'message',
  'mode',
  'revenue',
  'status',
  'subject',
  'timezone',
  'total',
])

function text(value: unknown): string | undefined {
  return typeof value === 'string' && value.trim() ? value : undefined
}

function safeDetails(payload: Record<string, unknown>): Record<string, string> {
  const details: Record<string, string> = {}
  for (const [key, value] of Object.entries(payload)) {
    if (!safeDetailKeys.has(key) || !['string', 'number', 'boolean'].includes(typeof value)) {
      continue
    }
    details[key] = String(value).slice(0, 300)
  }
  return details
}

function milliseconds(startedAt: string | undefined, completedAt: string | undefined) {
  if (!startedAt || !completedAt) return undefined
  const start = Date.parse(startedAt)
  const end = Date.parse(completedAt)
  if (!Number.isFinite(start) || !Number.isFinite(end) || end < start) return undefined
  return end - start
}

function terminalStatus(events: RunEvent[]): string {
  let status = 'running'
  for (const event of events) {
    status = terminalEvents[event.kind] ?? status
  }
  return status
}

export function graphStructureKey(model: ExecutionGraphModel): string {
  return JSON.stringify({
    nodes: model.nodes.map((node) => node.id),
    edges: model.edges.map((edge) => [edge.source, edge.target]),
  })
}

export function buildExecutionGraph(
  run: Run,
  projection: RunProjection = project(run.id, run.events),
): ExecutionGraphModel {
  const records: NodeRecord[] = []
  const byId = new Map<string, NodeRecord>()
  const activities = new Map<string, NodeRecord>()
  const payloadIds = new Map<string, string[]>()
  const rootId = `run:${run.id}:started`
  let root: NodeRecord | undefined
  let lastSequential: NodeRecord | undefined
  let status = terminalStatus(projection.events)

  const rememberPayloadId = (payloadId: string, nodeId: string) => {
    const ids = payloadIds.get(payloadId) ?? []
    ids.push(nodeId)
    payloadIds.set(payloadId, ids)
  }

  const addRecord = (record: NodeRecord, payloadId?: string) => {
    records.push(record)
    byId.set(record.node.id, record)
    if (payloadId) rememberPayloadId(payloadId, record.node.id)
    lastSequential = record
    return record
  }

  const uniqueId = (preferred: string, family: string) => {
    if (!byId.has(preferred)) return preferred
    const base = `${family}:${preferred}`
    let candidate = base
    let suffix = 2
    while (byId.has(candidate)) {
      candidate = `${base}:${suffix}`
      suffix += 1
    }
    return candidate
  }

  for (const event of projection.events) {
    if (event.kind === 'run.started') {
      if (root) continue
      const node: ExecutionNode = {
        id: rootId,
        kind: 'run',
        eventKind: event.kind,
        label:
          text(event.payload.question) ?? run.question ?? eventLabels[event.kind] ?? event.kind,
        status: 'running',
        details: safeDetails(event.payload),
        startedAt: event.at,
      }
      root = addRecord({ node }, run.id)
      continue
    }

    const activity = activityEvents[event.kind]
    if (activity) {
      const payloadId = text(event.payload.id)
      const key = `${activity.kind}:${payloadId ?? event.seq}`
      const existing = activities.get(key)
      if (existing) {
        if (activity.phase === 'completed') {
          existing.node.status = 'completed'
          existing.node.eventKind = event.kind
          existing.node.completedAt = event.at
          existing.node.details = { ...existing.node.details, ...safeDetails(event.payload) }
          existing.node.durationMs = milliseconds(existing.node.startedAt, event.at)
          lastSequential = existing
        }
        continue
      }

      const preferredId = payloadId ?? `${activity.kind}:${event.seq}`
      const parentPayloadId = text(event.payload.parent_id)
      const parentNodeId = parentPayloadId ? undefined : root?.node.id
      const node: ExecutionNode = {
        id: uniqueId(preferredId, activity.kind),
        kind: activity.kind,
        eventKind: event.kind,
        label: text(event.payload.label) ?? payloadId ?? eventLabels[event.kind] ?? event.kind,
        status: activity.phase === 'completed' ? 'completed' : 'running',
        details: safeDetails(event.payload),
        startedAt: activity.phase === 'started' ? event.at : undefined,
        completedAt: activity.phase === 'completed' ? event.at : undefined,
      }
      node.durationMs = milliseconds(node.startedAt, node.completedAt)
      const record = addRecord({ node, parentPayloadId, parentNodeId }, payloadId)
      activities.set(key, record)
      continue
    }

    if (event.kind === 'assistant.message.started') {
      const parentNodeId = lastSequential?.node.id ?? root?.node.id
      const node: ExecutionNode = {
        id: uniqueId(`assistant:${event.seq}`, 'assistant'),
        kind: 'assistant',
        eventKind: event.kind,
        label: eventLabels[event.kind] ?? event.kind,
        status: 'running',
        details: safeDetails(event.payload),
        startedAt: event.at,
      }
      const inputs = Array.isArray(event.payload.parent_ids)
        ? event.payload.parent_ids.filter(
            (id): id is string =>
              typeof id === 'string' && byId.get(id)?.node.status === 'completed',
          )
        : []
      addRecord({ node, parentNodeId, inputs })
      continue
    }

    const terminal = terminalEvents[event.kind]
    if (terminal) {
      const parentNodeId = lastSequential?.node.id ?? root?.node.id
      const node: ExecutionNode = {
        id: uniqueId(`run:${run.id}:terminal:${event.seq}`, 'run'),
        kind: 'run',
        eventKind: event.kind,
        label: eventLabels[event.kind] ?? event.kind,
        status: terminal,
        details: safeDetails(event.payload),
        startedAt: root?.node.startedAt,
        completedAt: event.at,
      }
      node.durationMs = milliseconds(node.startedAt, node.completedAt)
      addRecord({ node, parentNodeId })
      if (root) {
        root.node.status = terminal
        root.node.completedAt = event.at
        root.node.durationMs = milliseconds(root.node.startedAt, event.at)
      }
      for (const { node: pending } of records) {
        if (pending.status !== 'running') continue
        pending.status = terminal
        pending.completedAt = event.at
        pending.durationMs = milliseconds(pending.startedAt, event.at)
      }
      status = terminal
    }
  }

  const resolveParent = (record: NodeRecord): string | undefined => {
    if (record.parentNodeId) return byId.has(record.parentNodeId) ? record.parentNodeId : undefined
    if (!record.parentPayloadId) return root?.node.id
    if (byId.has(record.parentPayloadId)) return record.parentPayloadId
    const ids = payloadIds.get(record.parentPayloadId)
    return ids?.at(-1)
  }

  const edges: ExecutionEdge[] = []
  for (const record of records) {
    for (const source of record.inputs?.length ? new Set(record.inputs) : [resolveParent(record)]) {
      if (!source || source === record.node.id) continue
      record.node.parentId = source
      edges.push({
        id: `edge:${source}:${record.node.id}`,
        source,
        target: record.node.id,
        active: status === 'running' && record.node.status === 'running',
      })
    }
  }
  return { status, nodes: records.map((record) => record.node), edges }
}
