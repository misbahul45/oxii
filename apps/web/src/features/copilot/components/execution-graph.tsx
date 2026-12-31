'use client'

import dagre from '@dagrejs/dagre'
import {
  Background,
  BackgroundVariant,
  Controls,
  Handle,
  MiniMap,
  Position,
  ReactFlow,
  ReactFlowProvider,
  useReactFlow,
  type Edge,
  type Node,
  type NodeProps,
} from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { memo, useEffect, useMemo, useRef, useState } from 'react'

import { project, type Run } from '../run'
import {
  buildExecutionGraph,
  graphStructureKey,
  type ExecutionGraphModel,
  type ExecutionNode,
  type ExecutionNodeStatus,
} from './graph-model'

type FlowNodeData = Record<string, unknown> & { node: ExecutionNode }
type FlowNode = Node<FlowNodeData>
type FlowEdge = Edge<Record<string, unknown> & { active: boolean }>
type GraphCanvasProps = {
  model: ExecutionGraphModel
  structureKey: string
  modelKey: string
}

const nodeWidth = 232
const nodeHeight = 124
const nodeTypes = { execution: ExecutionNodeCard }

const statusLabels: Record<ExecutionNodeStatus, string> = {
  running: 'Berjalan',
  completed: 'Selesai',
  failed: 'Gagal',
  cancelled: 'Dihentikan',
}

const kindLabels: Record<ExecutionNode['kind'], string> = {
  run: 'Permintaan',
  tool: 'Alat',
  agent: 'Agen',
  worker: 'Pekerja',
  assistant: 'Asisten',
}

const statusStyles: Record<ExecutionNodeStatus, string> = {
  running: 'border-brand-orange bg-brand-orange/5',
  completed: 'border-emerald-500/50 bg-emerald-500/5',
  failed: 'border-red-500/50 bg-red-500/5',
  cancelled: 'border-muted-foreground/40 bg-muted/40',
}

const detailLabels: Record<string, string> = {
  basis: 'Dasar',
  count: 'Jumlah',
  currency: 'Mata uang',
  day: 'Hari',
  limit: 'Batas',
  message: 'Pesan',
  mode: 'Mode',
  revenue: 'Omzet',
  status: 'Status',
  subject: 'Subjek',
  timezone: 'Zona waktu',
  total: 'Total',
}

function formatDuration(durationMs: number): string {
  if (durationMs < 1000) return `${Math.round(durationMs)} ms`
  if (durationMs < 60000) {
    return `${(durationMs / 1000).toLocaleString('id-ID', { maximumFractionDigits: 1 })} detik`
  }
  const minutes = Math.floor(durationMs / 60000)
  const seconds = Math.round((durationMs % 60000) / 1000)
  return seconds ? `${minutes} menit ${seconds} detik` : `${minutes} menit`
}

function ExecutionNodeCard({ data, selected }: NodeProps<FlowNode>) {
  const { node } = data
  const isRoot = node.eventKind === 'run.started'
  const isTerminal = ['run.completed', 'run.failed', 'run.cancelled'].includes(node.eventKind)
  return (
    <div
      className={`w-full rounded-xl border p-3 shadow-sm transition-colors ${statusStyles[node.status]} ${selected ? 'ring-2 ring-brand-orange ring-offset-2 ring-offset-background' : ''}`}
      data-node-id={node.id}
      data-event-kind={node.eventKind}
    >
      {!isRoot && <Handle type="target" position={Position.Top} isConnectable={false} />}
      <div className="flex items-center justify-between gap-2 text-[11px] font-medium tracking-wide text-muted-foreground uppercase">
        <span>{kindLabels[node.kind]}</span>
        <span>{statusLabels[node.status]}</span>
      </div>
      <p className="mt-2 line-clamp-2 text-sm leading-5 font-medium break-words">{node.label}</p>
      {node.durationMs !== undefined && (
        <p className="mt-2 text-xs text-muted-foreground tabular-nums">
          Durasi {formatDuration(node.durationMs)}
        </p>
      )}
      {!isTerminal && <Handle type="source" position={Position.Bottom} isConnectable={false} />}
    </div>
  )
}

function layout(nodes: FlowNode[], edges: FlowEdge[]): FlowNode[] {
  const graph = new dagre.graphlib.Graph()
  graph.setDefaultEdgeLabel(() => ({}))
  graph.setGraph({ rankdir: 'TB', nodesep: 36, ranksep: 68, marginx: 24, marginy: 24 })
  for (const node of nodes) graph.setNode(node.id, { width: nodeWidth, height: nodeHeight })
  for (const edge of edges) graph.setEdge(edge.source, edge.target)
  dagre.layout(graph)
  return nodes.map((node) => {
    const position = graph.node(node.id)
    return {
      ...node,
      position: {
        x: (position?.x ?? 0) - nodeWidth / 2,
        y: (position?.y ?? 0) - nodeHeight / 2,
      },
      sourcePosition: Position.Bottom,
      targetPosition: Position.Top,
      style: { ...node.style, width: nodeWidth },
    }
  })
}

function Inspector({ node, close }: { node?: ExecutionNode; close: () => void }) {
  return (
    <aside
      aria-label="Detail aktivitas"
      className="absolute inset-x-0 bottom-0 z-20 max-h-[46%] overflow-auto border-t bg-background/95 p-4 shadow-lg backdrop-blur sm:inset-y-0 sm:right-0 sm:left-auto sm:max-h-none sm:w-80 sm:border-t-0 sm:border-l"
    >
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-sm font-semibold">Detail aktivitas</h2>
        {node && (
          <button
            type="button"
            className="text-xs text-muted-foreground underline underline-offset-4"
            onClick={close}
          >
            Tutup
          </button>
        )}
      </div>
      {node ? (
        <div className="mt-3 space-y-3 text-sm">
          <div>
            <p className="text-xs text-muted-foreground">{kindLabels[node.kind]}</p>
            <p className="mt-1 font-medium break-words">{node.label}</p>
          </div>
          <p className="text-xs text-muted-foreground">Status: {statusLabels[node.status]}</p>
          {node.durationMs !== undefined && (
            <p className="text-xs tabular-nums">Durasi: {formatDuration(node.durationMs)}</p>
          )}
          {Object.entries(node.details).length > 0 ? (
            <dl className="space-y-2 border-t pt-3">
              {Object.entries(node.details).map(([key, value]) => (
                <div
                  key={key}
                  className="grid grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)] gap-2 text-xs"
                >
                  <dt className="text-muted-foreground">{detailLabels[key] ?? key}</dt>
                  <dd className="[overflow-wrap:anywhere] break-words">{value}</dd>
                </div>
              ))}
            </dl>
          ) : (
            <p className="border-t pt-3 text-xs text-muted-foreground">
              Tidak ada detail tambahan.
            </p>
          )}
        </div>
      ) : (
        <p className="mt-3 text-xs leading-5 text-muted-foreground">
          Pilih node untuk melihat status, durasi, dan detail yang aman.
        </p>
      )}
    </aside>
  )
}

function GraphCanvas({ model, structureKey }: GraphCanvasProps) {
  const { fitView } = useReactFlow<FlowNode, FlowEdge>()
  const container = useRef<HTMLDivElement>(null)
  const [selectedId, setSelectedId] = useState<string>()
  const flowEdges = useMemo<FlowEdge[]>(
    () =>
      model.edges.map((edge) => ({
        ...edge,
        type: 'smoothstep',
        animated: edge.active,
        data: { active: edge.active },
        style: {
          stroke: edge.active ? '#f97316' : '#a1a1aa',
          strokeWidth: edge.active ? 2 : 1.5,
        },
      })),
    [model.edges],
  )
  const flowNodes = useMemo<FlowNode[]>(
    () =>
      layout(
        model.nodes.map((node) => ({
          id: node.id,
          type: 'execution',
          data: { node },
          position: { x: 0, y: 0 },
        })),
        flowEdges,
      ),
    [model.nodes, flowEdges],
  )
  const selected = model.nodes.find((node) => node.id === selectedId)

  useEffect(() => {
    void fitView({ padding: 0.16, duration: 180, maxZoom: 1 })
  }, [fitView, structureKey])

  useEffect(() => {
    const element = container.current
    if (!element || typeof ResizeObserver === 'undefined') return
    const observer = new ResizeObserver(() => {
      void fitView({ padding: 0.16, duration: 0, maxZoom: 1 })
    })
    observer.observe(element)
    return () => observer.disconnect()
  }, [fitView])

  return (
    <div ref={container} className="relative h-full min-h-0 w-full overflow-hidden">
      <ReactFlow<FlowNode, FlowEdge>
        nodes={flowNodes}
        edges={flowEdges}
        nodeTypes={nodeTypes}
        fitView
        fitViewOptions={{ padding: 0.16, maxZoom: 1 }}
        minZoom={0.2}
        maxZoom={1.8}
        nodesConnectable={false}
        onNodeClick={(_, node) => setSelectedId(node.id)}
        onPaneClick={() => setSelectedId(undefined)}
      >
        <Background variant={BackgroundVariant.Dots} gap={20} size={1} color="#d4d4d8" />
        <Controls position="top-right" showInteractive={false} aria-label="Kontrol grafik" />
        {model.nodes.length > 10 && (
          <MiniMap
            position="bottom-right"
            pannable
            zoomable
            ariaLabel="Peta grafik"
            nodeColor="#d4d4d8"
            maskColor="rgba(0, 0, 0, 0.12)"
          />
        )}
      </ReactFlow>
      <div className="pointer-events-none absolute top-3 left-3 z-10 rounded-md bg-background/90 px-3 py-2 text-xs text-muted-foreground shadow-sm">
        {model.nodes.length} aktivitas · pilih untuk melihat detail
      </div>
      {selected && <Inspector node={selected} close={() => setSelectedId(undefined)} />}
    </div>
  )
}

const GraphCanvasMemo = memo(GraphCanvas, (previous, next) => previous.modelKey === next.modelKey)

export function ExecutionGraph({ run }: { run: Run }) {
  const projection = useMemo(() => project(run.id, run.events), [run.id, run.events])
  const model = useMemo(() => buildExecutionGraph(run, projection), [run, projection])
  const structureKey = graphStructureKey(model)
  const modelKey = JSON.stringify(model)

  if (model.nodes.length === 0) {
    return (
      <div className="flex h-full min-h-0 w-full items-center justify-center p-6 text-center text-sm text-muted-foreground">
        Belum ada aktivitas untuk ditampilkan.
      </div>
    )
  }

  return (
    <div className="h-full min-h-0 w-full">
      <ReactFlowProvider>
        <GraphCanvasMemo
          key={run.id}
          model={model}
          structureKey={structureKey}
          modelKey={modelKey}
        />
      </ReactFlowProvider>
    </div>
  )
}
