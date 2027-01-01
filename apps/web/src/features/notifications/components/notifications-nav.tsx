'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'

import { cn } from '@/lib/utils'

const NAV_ITEMS = [
  { href: '/notifications', label: 'Daftar Notifikasi' },
  { href: '/notifications/preferences', label: 'Preferensi' },
] as const

export function NotificationsNav() {
  const pathname = usePathname()

  return (
    <nav
      aria-label="Navigasi notifikasi"
      className="flex flex-wrap gap-2 border-b border-border pb-3"
    >
      {NAV_ITEMS.map((item) => {
        const isActive =
          item.href === '/notifications'
            ? pathname === '/notifications'
            : pathname.startsWith(item.href)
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
