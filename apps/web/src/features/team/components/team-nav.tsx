'use client'

import { useQuery } from '@tanstack/react-query'
import { LogOut, Menu } from 'lucide-react'
import Image from 'next/image'
import Link from 'next/link'
import { usePathname } from 'next/navigation'

import { ThemeSwitcher } from '@/components/shared/theme-switcher'
import { Button } from '@/components/ui/button'
import {
  Sheet,
  SheetClose,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from '@/components/ui/sheet'
import { fetchSessionUser } from '@/features/auth/api/auth.api'
import { useLogout } from '@/features/auth/hooks/use-auth'

const NAV_ITEMS = [
  { href: '/dashboard', label: 'Ringkasan' },
  { href: '/workspace', label: 'Bisnis Saya' },
  { href: '/team', label: 'Tim (Arsip)' },
  { href: '/settings', label: 'Pengaturan' },
  { href: '/account/security', label: 'Keamanan' },
] as const

function isActivePath(pathname: string, href: string): boolean {
  if (href === '/workspace') {
    return pathname === '/workspace' || pathname.startsWith('/workspaces')
  }
  return pathname === href || pathname.startsWith(`${href}/`)
}

export function TeamNav() {
  const pathname = usePathname() ?? ''
  const { data: user } = useQuery({
    queryKey: ['auth-session-user'],
    queryFn: fetchSessionUser,
    retry: false,
    staleTime: 60_000,
  })
  const logout = useLogout()

  return (
    <header className="sticky top-0 z-40 h-16 w-full shrink-0 border-b border-border bg-background lg:h-[72px]">
      <div className="mx-auto flex h-full max-w-6xl items-center justify-between gap-4 px-4 sm:px-6">
        <Link
          href="/dashboard"
          aria-label="Ringkasan OXII"
          className="relative block aspect-[4/1] w-[84px] shrink-0 rounded-md outline-offset-4 focus-visible:outline-2 focus-visible:outline-ring sm:w-[104px]"
        >
          <Image
            src="/logo.png"
            alt="OXII"
            fill
            priority
            sizes="104px"
            className="pointer-events-none object-contain select-none"
          />
        </Link>

        <nav aria-label="Navigasi utama" className="hidden items-center gap-1 lg:flex">
          {NAV_ITEMS.map((item) => {
            const active = isActivePath(pathname, item.href)
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={active ? 'page' : undefined}
                className={
                  active
                    ? 'relative rounded-md px-3.5 py-2 text-sm font-semibold text-foreground after:absolute after:inset-x-3.5 after:bottom-0 after:h-0.5 after:rounded-full after:bg-foreground focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring'
                    : 'rounded-md px-3.5 py-2 text-sm font-medium text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring'
                }
              >
                {item.label}
              </Link>
            )
          })}
        </nav>

        <div className="flex shrink-0 items-center gap-2.5">
          <div className="hidden sm:block">
            <ThemeSwitcher />
          </div>
          {user ? (
            <span
              data-testid="team-nav-email"
              className="hidden max-w-[12rem] truncate text-xs text-muted-foreground lg:inline"
            >
              {user.email}
            </span>
          ) : null}
          <Button
            type="button"
            variant="outline"
            size="sm"
            className="hidden h-9 rounded-lg px-3.5 text-xs font-medium lg:inline-flex"
            aria-label="Keluar"
            onClick={() => logout.mutate()}
            disabled={logout.isPending}
          >
            <LogOut aria-hidden="true" className="mr-1.5 size-3.5" />
            Keluar
          </Button>

          <Sheet>
            <SheetTrigger asChild>
              <Button
                type="button"
                variant="ghost"
                size="icon"
                aria-label="Buka navigasi"
                className="size-9 shrink-0 rounded-lg text-foreground lg:hidden"
              >
                <Menu className="size-5" aria-hidden="true" />
              </Button>
            </SheetTrigger>
            <SheetContent
              side="right"
              aria-describedby={undefined}
              className="oxii-shell flex w-[min(90vw,340px)] flex-col overflow-y-auto border-border bg-background text-foreground"
            >
              <SheetHeader className="px-6 pt-7">
                <SheetTitle className="text-left">
                  <Image
                    src="/logo.png"
                    alt="OXII"
                    width={104}
                    height={26}
                    className="h-6 w-[104px] object-contain"
                  />
                </SheetTitle>
              </SheetHeader>
              <nav aria-label="Navigasi seluler" className="mt-4 flex flex-col px-6">
                {NAV_ITEMS.map((item) => {
                  const active = isActivePath(pathname, item.href)
                  return (
                    <SheetClose asChild key={item.href}>
                      <Link
                        href={item.href}
                        aria-current={active ? 'page' : undefined}
                        className={
                          active
                            ? 'rounded-lg bg-muted px-3 py-2.5 text-sm font-semibold text-foreground focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring'
                            : 'rounded-lg px-3 py-2.5 text-sm font-medium text-muted-foreground hover:bg-muted hover:text-foreground focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring'
                        }
                      >
                        {item.label}
                      </Link>
                    </SheetClose>
                  )
                })}
              </nav>
              <div className="mt-auto space-y-4 border-t border-border p-6">
                {user ? (
                  <p className="truncate text-xs font-medium text-muted-foreground">{user.email}</p>
                ) : null}
                <div className="flex items-center justify-between">
                  <span className="text-sm text-muted-foreground">Tema</span>
                  <ThemeSwitcher />
                </div>
                <Button
                  type="button"
                  variant="outline"
                  className="h-9 w-full rounded-lg"
                  onClick={() => logout.mutate()}
                  disabled={logout.isPending}
                >
                  <LogOut aria-hidden="true" className="mr-2 size-4" />
                  Keluar
                </Button>
              </div>
            </SheetContent>
          </Sheet>
        </div>
      </div>
    </header>
  )
}
