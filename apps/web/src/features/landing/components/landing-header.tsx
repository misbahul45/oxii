'use client'

import { ArrowUpRight, Menu } from 'lucide-react'
import Link from 'next/link'
import { useRef } from 'react'
import { ThemeSwitcher } from '@/components/shared/theme-switcher'
import { Button } from '@/components/ui/button'
import {
  Sheet,
  SheetClose,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from '@/components/ui/sheet'
import { landingLinks } from '../lib/landing-links'

export function LandingHeader({ hasSession }: { hasSession: boolean }) {
  const selectedSection = useRef<string | null>(null)

  return (
    <header className="landing-header" data-landing-header="">
      <div className="landing-shell flex h-full items-center justify-between gap-4">
        <a
          href="#top"
          className="landing-logo-slot landing-home rounded-md outline-offset-4"
          aria-label="OXII home"
        >
          <span className="landing-logo-target" data-logo-target="" />
          <span
            aria-hidden="true"
            className="landing-static-wordmark text-lg font-semibold tracking-tight"
          >
            OXII
          </span>
        </a>
        <nav aria-label="Primary" className="flex items-center gap-2 sm:gap-3">
          <div className="hidden items-center gap-6 text-sm font-medium lg:flex">
            {landingLinks.map(({ label, href }) => (
              <a key={href} href={href} className="landing-nav-link">
                {label}
              </a>
            ))}
          </div>
          <div className="landing-theme hidden lg:block">
            <ThemeSwitcher />
          </div>
          {!hasSession && (
            <Link
              href="/login"
              className="landing-nav-link hidden text-sm font-medium md:inline-flex"
            >
              Sign in
            </Link>
          )}
          <Button asChild className="landing-primary min-h-10 px-3 sm:px-4">
            <Link href={hasSession ? '/dashboard' : '/login'}>
              {hasSession ? 'Open workspace' : 'Get started'}
              <ArrowUpRight aria-hidden="true" className="hidden sm:block" />
            </Link>
          </Button>
          <div className="landing-mobile-menu lg:hidden">
            <Sheet>
              <SheetTrigger asChild>
                <Button variant="ghost" className="size-11" aria-label="Open navigation">
                  <Menu aria-hidden="true" />
                </Button>
              </SheetTrigger>
              <SheetContent
                onCloseAutoFocus={(event) => {
                  const href = selectedSection.current
                  selectedSection.current = null
                  if (!href) return
                  const section = document.getElementById(href.slice(1))
                  if (!section) return
                  event.preventDefault()
                  section.focus({ preventScroll: true })
                }}
              >
                <SheetHeader>
                  <SheetTitle>Explore OXII</SheetTitle>
                  <SheetDescription className="sr-only">Public site navigation</SheetDescription>
                </SheetHeader>
                <div className="grid gap-1 px-4">
                  {landingLinks.map(({ label, href }) => (
                    <SheetClose key={href} asChild>
                      <a
                        href={href}
                        className="landing-nav-link py-3"
                        onClick={() => {
                          selectedSection.current = href
                        }}
                      >
                        {label}
                      </a>
                    </SheetClose>
                  ))}
                  {!hasSession && (
                    <SheetClose asChild>
                      <Link href="/login" className="landing-nav-link py-3">
                        Sign in
                      </Link>
                    </SheetClose>
                  )}
                </div>
                <div className="px-3">
                  <ThemeSwitcher />
                </div>
              </SheetContent>
            </Sheet>
          </div>
        </nav>
      </div>
    </header>
  )
}
