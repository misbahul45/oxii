'use client'

import { JobEventItem } from '@/lib/types/api'

interface JobEventsProps {
  jobEvents: JobEventItem[]
}

export function JobEvents({ jobEvents }: JobEventsProps) {
  if (jobEvents.length === 0) {
    return <p className="text-muted-foreground text-sm">No events</p>
  }

  return (
    <ul className="list-disc pl-5 space-y-1 text-xs text-muted-foreground">
      {jobEvents.map((event) => (
        <li key={event.event_id}>
          <span className="font-medium">{event.event_type}</span>
          <span className="text-xs ml-2">
            {event.workflow_node || '—'}
            at {event.created_at}
          </span>
          {event.message && (
            <span className="ml-2 text-xs">
              - {event.message}
            </span>
          )}
        </li>
      ))}
    </ul>
  )
}