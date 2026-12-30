'use client'

import { useQuery } from '@tanstack/react-query'
import { ArrowUpRight, LogOut, Menu } from 'lucide-react'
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
  { href: '/dashboard', label: 'Dashboard' },
  { href: '/jobs', label: 'Jobs' },
  { href: '/copilot', label: 'Copilot' },
  { href: '/knowledge', label: 'Knowledge' },
  { href: '/workspace', label: 'Workspace' },
  { href: '/team', label: 'Team' },
  { href: '/account/security', label: 'Security' },
  { href: '/settings', label: 'Settings' },
] as const

function isActivePath(pathname: string, href: string): boolean {
  if (href === '/workspace') {
    return pathname === '/workspace' || pathname.startsWith('/workspaces')
  }
  return pathname === href || pathname.startsWith(`${href}/`)
}

export function TeamNav() {
  const pathname = usePathname()
  const { data: user } = useQuery({
    queryKey: ['session'],
    queryFn: fetchSessionUser,
    retry: false,
  })
  const logout = useLogout()

  return (
    <header className="sticky top-0 z-40 h-16 w-full shrink-0 border-b border-border/75 bg-background/90 backdrop-blur-md sm:h-18">
      <div className="h-full w-full px-4 sm:px-6">
        <div className="mx-auto grid h-full w-full max-w-6xl grid-cols-[auto_1fr_auto] items-center gap-4">
          <Link
            href="/dashboard"
            aria-label="OXII dashboard"
            className="relative block aspect-[4/1] w-[84px] shrink-0 justify-self-start rounded-md outline-offset-4 sm:w-[104px]"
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

          <nav
            aria-label="Primary navigation"
            className="hidden items-center justify-center gap-4 justify-self-center lg:flex xl:gap-6"
          >
            {NAV_ITEMS.map((item) => {
              const active = isActivePath(pathname, item.href)
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  aria-current={active ? 'page' : undefined}
                  className={`group relative py-3 text-[13px] font-medium tracking-[-0.01em] whitespace-nowrap transition-colors duration-200 hover:text-foreground focus-visible:text-foreground ${
                    active ? 'text-foreground' : 'text-muted-foreground'
                  }`}
                >
                  {item.label}
                  <span
                    aria-hidden="true"
                    className={`absolute inset-x-0 bottom-1.5 h-0.5 origin-left bg-linear-to-r from-brand-amber to-brand-orange transition-transform duration-200 ${
                      active
                        ? 'scale-x-100'
                        : 'scale-x-0 group-hover:scale-x-100 group-focus-visible:scale-x-100'
                    }`}
                  />
                </Link>
              )
            })}
          </nav>

          <div className="col-start-3 flex shrink-0 items-center justify-end gap-2 justify-self-end sm:gap-3">
            <div className="hidden sm:block">
              <ThemeSwitcher />
            </div>

            <div aria-hidden="true" className="hidden h-5 w-px bg-border sm:block" />

            {user ? (
              <>
                <span className="hidden max-w-[12rem] truncate text-xs text-muted-foreground xl:inline">
                  {user.email}
                </span>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  className="hidden h-9 rounded-xl px-3.5 text-xs font-medium lg:inline-flex"
                  aria-label="Sign out"
                  onClick={() => logout.mutate()}
                  disabled={logout.isPending}
                >
                  <LogOut aria-hidden="true" />
                  Sign out
                </Button>
              </>
            ) : null}

            <Sheet>
              <SheetTrigger asChild>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  aria-label="Open navigation menu"
                  className="size-9 shrink-0 rounded-xl text-foreground hover:bg-card lg:hidden"
                >
                  <Menu className="size-5" aria-hidden="true" />
                </Button>
              </SheetTrigger>
              <SheetContent
                side="right"
                aria-describedby={undefined}
                className="flex w-[min(90vw,380px)] flex-col overflow-y-auto border-border bg-background text-foreground"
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
                <nav aria-label="Mobile navigation" className="mt-5 flex flex-col px-6">
                  {NAV_ITEMS.map((item) => {
                    const active = isActivePath(pathname, item.href)
                    return (
                      <SheetClose key={item.href} asChild>
                        <Link
                          href={item.href}
                          aria-current={active ? 'page' : undefined}
                          className={`group flex items-center justify-between gap-3 border-b border-border py-4 font-heading text-lg font-medium tracking-tight transition-colors hover:text-foreground dark:hover:text-primary ${
                            active
                              ? 'font-semibold text-amber-800 dark:text-primary'
                              : 'text-muted-foreground'
                          }`}
                        >
                          {item.label}
                          <ArrowUpRight
                            aria-hidden="true"
                            className={`size-5 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5 ${
                              active
                                ? 'text-amber-800 dark:text-primary'
                                : 'text-muted-foreground/60'
                            }`}
                          />
                        </Link>
                      </SheetClose>
                    )
                  })}
                  <div className="flex items-center justify-between py-5">
                    <span className="text-sm font-medium">Appearance</span>
                    <ThemeSwitcher />
                  </div>
                </nav>
                <div className="mt-auto flex flex-col gap-3 px-6 py-8">
                  {user ? (
                    <>
                      <p className="truncate text-xs text-muted-foreground">{user.email}</p>
                      <Button
                        type="button"
                        variant="outline"
                        className="h-11 w-full rounded-xl text-sm font-medium"
                        onClick={() => logout.mutate()}
                        disabled={logout.isPending}
                      >
                        <LogOut aria-hidden="true" />
                        Sign out
                      </Button>
                    </>
                  ) : null}
                </div>
              </SheetContent>
            </Sheet>
          </div>
        </div>
      </div>
    </header>
  )
}
