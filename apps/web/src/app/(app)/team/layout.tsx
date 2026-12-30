import type { ReactNode } from 'react'

import { TeamNav } from '@/features/team/components/team-nav'

export default function TeamLayout({ children }: { children: ReactNode }) {
  return (
    <div className="flex h-svh [scrollbar-gutter:stable] flex-col overflow-y-auto">
      <TeamNav />
      {children}
    </div>
  )
}
