'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'

import { cn } from '@/lib/utils'

type PolicyNavProps = {
  activePolicyId?: string | null
}

export function PolicyNav({ activePolicyId }: PolicyNavProps) {
  const pathname = usePathname()
  const activateHref = activePolicyId
    ? `/automation/policies/${encodeURIComponent(activePolicyId)}/activate`
    : '/automation/policies/activate'

  const items = [
    { href: '/automation-policy', label: 'Batas & Riwayat' },
    { href: activateHref, label: 'Aktivasi Revisi' },
  ]

  return (
    <nav
      aria-label="Navigasi kebijakan otomatisasi"
      className="flex flex-wrap gap-2 border-b border-border pb-3"
    >
      {items.map((item) => {
        const isActive =
          item.href === '/automation-policy'
            ? pathname === '/automation-policy'
            : pathname.startsWith('/automation/policies')
        return (
          <Link
            key={item.href}
            href={item.href}
            aria-current={isActive ? 'page' : undefined}
            className={cn(
              'relative inline-flex min-h-9 items-center rounded-md px-3 py-1.5 text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring',
              isActive
                ? 'bg-muted text-foreground after:absolute after:inset-x-2 after:-bottom-3 after:h-0.5 after:bg-foreground'
                : 'text-muted-foreground hover:bg-muted/60 hover:text-foreground',
            )}
          >
            {item.label}
          </Link>
        )
      })}
    </nav>
  )
}
