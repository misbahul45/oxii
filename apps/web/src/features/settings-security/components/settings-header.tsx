'use client'

import Image from 'next/image'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { Menu } from 'lucide-react'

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
import { useLogout } from '@/features/auth/hooks/use-auth'

const NAV_LINKS = [
  { label: 'Ringkasan', href: '/dashboard' },
  { label: 'Bisnis Saya', href: '/workspace' },
  { label: 'Pengaturan', href: '/settings' },
  { label: 'Privasi', href: '/settings/privacy' },
  { label: 'Izin AI', href: '/settings/consent/revoke' },
  { label: 'Keamanan', href: '/account/security' },
] as const

function isActiveRoute(pathname: string, href: string): boolean {
  if (href === '/settings') return pathname === '/settings'
  return pathname === href || pathname.startsWith(`${href}/`)
}

export function SettingsHeader() {
  const pathname = usePathname() ?? ''
  const logout = useLogout()

  return (
    <header className="sticky top-0 z-40 border-b border-border bg-background">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6 lg:h-[72px] lg:px-10">
        <Link href="/dashboard" className="flex shrink-0 items-center gap-2 rounded-lg py-1">
          <Image
            src="/logo.png"
            alt="OXII"
            width={112}
            height={28}
            className="h-7 w-28 object-contain"
            priority
          />
        </Link>

        <nav aria-label="Navigasi pengaturan" className="hidden items-center gap-1 lg:flex">
          {NAV_LINKS.map(({ label, href }) => {
            const active = isActiveRoute(pathname, href)
            return (
              <Link
                key={href}
                href={href}
                aria-current={active ? 'page' : undefined}
                className={
                  active
                    ? 'relative px-3.5 py-2 text-sm font-semibold text-foreground after:absolute after:inset-x-3.5 after:bottom-0 after:h-0.5 after:rounded-full after:bg-primary'
                    : 'px-3.5 py-2 text-sm font-medium text-muted-foreground transition-colors hover:text-foreground'
                }
              >
                {label}
              </Link>
            )
          })}
        </nav>

        <div className="flex shrink-0 items-center gap-2.5">
          <div className="hidden items-center gap-2.5 lg:flex">
            <ThemeSwitcher />
            <div aria-hidden="true" className="h-5 w-px bg-border" />
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="h-9 rounded-lg px-4 font-medium"
              onClick={() => logout.mutate()}
              disabled={logout.isPending}
            >
              Keluar
            </Button>
          </div>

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
              className="oxii-shell flex w-[min(90vw,360px)] flex-col overflow-y-auto border-border bg-background text-foreground"
            >
              <SheetHeader className="px-6 pt-7">
                <SheetTitle className="text-left">
                  <Image
                    src="/logo.png"
                    alt="OXII"
                    width={112}
                    height={28}
                    className="h-7 w-28 object-contain"
                  />
                </SheetTitle>
              </SheetHeader>

              <nav aria-label="Navigasi pengaturan seluler" className="mt-5 flex flex-col px-6">
                {NAV_LINKS.map(({ label, href }) => {
                  const active = isActiveRoute(pathname, href)
                  return (
                    <SheetClose asChild key={href}>
                      <Link
                        href={href}
                        aria-current={active ? 'page' : undefined}
                        className={
                          active
                            ? 'rounded-lg bg-muted px-3 py-2.5 text-sm font-semibold text-foreground'
                            : 'rounded-lg px-3 py-2.5 text-sm font-medium text-muted-foreground hover:bg-muted hover:text-foreground'
                        }
                      >
                        {label}
                      </Link>
                    </SheetClose>
                  )
                })}
              </nav>

              <div className="mt-auto border-t border-border p-6">
                <div className="mb-4 flex items-center justify-between">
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
