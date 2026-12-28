'use client'

import { useOrchestratorExecution } from '@/features/orchestrator/hooks/use-orchestrator'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Loader2 } from 'lucide-react'
import { Badge } from '@/components/ui/badge'

interface ExecutionTimelineProps {
  jobId: string
}

export function ExecutionTimeline({ jobId }: ExecutionTimelineProps) {
  const { execution, isLoading, error } = useOrchestratorExecution(jobId)

  if (isLoading) {
    return (
      <Card className="p-6">
        <Loader2 className="margin-auto size-6 animate-spin" aria-hidden="true" />
        <p>Loading execution state...</p>
      </Card>
    )
  }

  if (error) {
    return (
      <Card className="p-6">
        <p className="text-red-600">{error}</p>
      </Card>
    )
  }

  if (!execution) {
    return (
      <Card className="p-6 text-center text-muted-foreground">
        <p>No execution data available</p>
      </Card>
    )
  }

  return (
    <Card className="p-6">
      <CardHeader>
        <CardTitle>Execution Timeline</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {/* Current Status */}
          <div>
            <p className="text-sm text-muted-foreground">Current Status</p>
            <Badge
              variant={
                execution.status === 'completed'
                  ? 'default'
                  : execution.status === 'failed'
                    ? 'destructive'
                    : execution.status === 'running'
                      ? 'secondary'
                      : 'outline'
              }
            >
              {execution.status}
            </Badge>
          </div>

          {/* Current Node */}
          {execution.current_node && (
            <div>
              <p className="text-sm text-muted-foreground">Current Node</p>
              <p className="font-mono text-sm">{execution.current_node}</p>
            </div>
          )}

          {/* Execution Timeline */}
          {execution.execution_timeline && execution.execution_timeline.length > 0 && (
            <div>
              <p className="text-sm text-muted-foreground">Timeline</p>
              <ul className="list-disc space-y-1 pl-5 text-xs">
                {execution.execution_timeline.map((step, i) => (
                  <li key={i}>
                    <span className="font-mono">{step.node}</span>
                    <span className="ml-2 text-xs text-muted-foreground tabular-nums">
                      {step.started_at} → {step.completed_at || 'ongoing'}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Result */}
          {execution.result && (
            <div>
              <p className="text-sm text-muted-foreground">Result</p>
              <pre className="overflow-x-auto font-mono text-xs leading-relaxed">
                {JSON.stringify(execution.result, null, 2)}
              </pre>
            </div>
          )}

          {/* Errors */}
          {execution.errors && execution.errors.length > 0 && (
            <div>
              <p className="text-sm text-muted-foreground">Errors</p>
              <ul className="list-disc space-y-1 pl-5 text-xs text-red-600">
                {execution.errors.map((err, i) => (
                  <li key={i}>{err.message || err.code || 'Unknown error'}</li>
                ))}
              </ul>
            </div>
          )}

          {/* Checkpoint */}
          {execution.checkpoint_id && (
            <div>
              <p className="text-sm text-muted-foreground">Checkpoint</p>
              <Badge variant="outline">{execution.checkpoint_id}</Badge>
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  )
}
