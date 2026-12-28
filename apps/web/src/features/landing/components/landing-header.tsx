'use client'

import { useId, useRef } from 'react'

import Image from 'next/image'
import Link from 'next/link'

import { gsap } from 'gsap'
import { useGSAP } from '@gsap/react'
import { ScrollTrigger } from 'gsap/dist/ScrollTrigger'

import {
  ArrowUpRight,
  Menu,
} from 'lucide-react'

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

import { landingLinks } from '../lib/landing-links'

gsap.registerPlugin(useGSAP, ScrollTrigger)

interface LandingHeaderProps {
  hasSession: boolean
}

function smoothstep(value: number) {
  const t = Math.min(
    1,
    Math.max(0, value),
  )

  return t * t * (3 - 2 * t)
}

export function LandingHeader({
  hasSession,
}: LandingHeaderProps) {
  const headerRef = useRef<HTMLElement>(null)

  const shellRef = useRef<HTMLDivElement>(null)

  const surfaceRef = useRef<HTMLDivElement>(null)

  const contentRef = useRef<HTMLDivElement>(null)

  const navigationRef = useRef<HTMLElement>(null)

  const logoRef = useRef<HTMLAnchorElement>(null)

  const actionsRef = useRef<HTMLDivElement>(null)

  const borderRef = useRef<SVGRectElement>(null)

  const dividerRef = useRef<HTMLDivElement>(null)

  const gradientId = useId().replace(
    /[^a-zA-Z0-9_-]/g,
    '',
  )

  useGSAP(
    () => {
      const header = headerRef.current
      const shell = shellRef.current
      const surface = surfaceRef.current

      const content = contentRef.current

      const navigation = navigationRef.current

      const logo = logoRef.current
      const actions = actionsRef.current

      const border = borderRef.current
      const divider = dividerRef.current

      if (
        !header ||
        !shell ||
        !surface ||
        !content ||
        !navigation ||
        !logo ||
        !actions ||
        !border
      ) {
        return
      }

      const media = gsap.matchMedia()

      media.add(
        '(prefers-reduced-motion: no-preference)',
        () => {
          const geometry = {
            initialWidth: 0,
            floatingWidth: 0,
            horizontalInset: 0,
            floatingOffset: 0,
          }

          const state = {
            progress: 0,
          }

          /**
           * Measure actual content.
           */

          const measure = () => {
            const viewportWidth =
              document.documentElement.clientWidth

            const desktop = viewportWidth >= 1024

            const navWidth =
              navigation.getBoundingClientRect().width

            const logoWidth =
              logo.getBoundingClientRect().width

            const actionWidth =
              actions.getBoundingClientRect().width

            const sideWidth = Math.max(
              logoWidth,
              actionWidth,
            )

            const initialWidth = Math.min(
              viewportWidth - (desktop ? 80 : 32),
              1280,
            )

            const requiredDesktopWidth =
              navWidth +
              2 * sideWidth +
              96

            const floatingWidth = desktop
              ? Math.min(
                  initialWidth,
                  Math.max(
                    requiredDesktopWidth,
                    760,
                  ),
                )
              : Math.min(
                  viewportWidth - 40,
                  580,
                )

            geometry.initialWidth = initialWidth

            geometry.floatingWidth =
              floatingWidth

            const surfaceWidth = desktop
              ? Math.min(
                  viewportWidth - 32,
                  floatingWidth + 40,
                )
              : Math.min(
                  viewportWidth - 16,
                  floatingWidth + 24,
                )

            geometry.horizontalInset =
              (viewportWidth - surfaceWidth) / 2

            geometry.floatingOffset =
              desktop ? 16 : 10
          }

          const setShellY = gsap.quickSetter(
            shell,
            'y',
            'px',
          )

          const setLeft = gsap.quickSetter(
            surface,
            'left',
            'px',
          )

          const setRight = gsap.quickSetter(
            surface,
            'right',
            'px',
          )

          const setRadius = gsap.quickSetter(
            surface,
            'borderRadius',
            'px',
          )

          const setContentWidth = gsap.quickSetter(
            content,
            'width',
            'px',
          )

          /**
           * Scroll transition.
           */

          const update = () => {
            const p = smoothstep(state.progress)

            const borderProgress = smoothstep(
              (state.progress - 0.12) / 0.88,
            )

            const currentWidth =
              geometry.initialWidth +
              (
                geometry.floatingWidth -
                geometry.initialWidth
              ) *
                p

            const currentInset =
              geometry.horizontalInset * p

            const radius = 22 * p

            const offset =
              geometry.floatingOffset * p

            setShellY(offset)

            setLeft(currentInset)
            setRight(currentInset)

            setRadius(radius)

            setContentWidth(currentWidth)

            surface.style.setProperty(
              '--header-opacity',
              String(0.82 + 0.12 * p),
            )

            surface.style.setProperty(
              '--header-blur',
              `${12 + 12 * p}px`,
            )

            surface.style.boxShadow = `
              0 ${12 * p}px
              ${40 * p}px
              rgba(0,0,0,${0.1 * p})
            `

            border.setAttribute(
              'rx',
              String(radius),
            )

            border.setAttribute(
              'ry',
              String(radius),
            )

            border.style.strokeDashoffset =
              String(1 - borderProgress)

            border.style.opacity =
              String(borderProgress)

            if (divider) {
              divider.style.opacity =
                String(1 - p)
            }
          }

          measure()

          const timeline = gsap.timeline({
            scrollTrigger: {
              start: 0,
              end: 180,
              scrub: 0.35,
              invalidateOnRefresh: true,

              onRefreshInit: measure,

              onRefresh: () => {
                update()
              },
            },
          })

          timeline.to(state, {
            progress: 1,
            duration: 1,
            ease: 'none',
            onUpdate: update,
          })

          update()

          /**
           * Initial navigation entrance.
           */

          const entrance = gsap.timeline({
            defaults: {
              ease: 'power3.out',
            },
          })

          entrance
            .from(
              logo,
              {
                opacity: 0,
                y: -5,
                duration: 0.6,
              },
              0,
            )
            .from(
              navigation.querySelectorAll(
                '[data-oxii-nav-link]',
              ),
              {
                opacity: 0,
                y: -6,
                duration: 0.65,
                stagger: 0.045,
              },
              0.06,
            )
            .from(
              actions,
              {
                opacity: 0,
                y: -5,
                duration: 0.65,
              },
              0.14,
            )

          /**
           * Recalculate geometry on font,
           * navigation or viewport changes.
           */

          let disposed = false
          let frame = 0

          const refresh = () => {
            cancelAnimationFrame(frame)

            frame = requestAnimationFrame(() => {
              if (disposed) return

              measure()
              update()
            })
          }

          const observer = new ResizeObserver(
            refresh,
          )

          observer.observe(navigation)
          observer.observe(logo)
          observer.observe(actions)

          window.addEventListener(
            'resize',
            refresh,
          )

          void document.fonts.ready.then(refresh)

          return () => {
            disposed = true

            cancelAnimationFrame(frame)

            observer.disconnect()

            window.removeEventListener(
              'resize',
              refresh,
            )

            surface.style.removeProperty('left')

            surface.style.removeProperty('right')

            surface.style.removeProperty(
              'border-radius',
            )

            surface.style.removeProperty(
              '--header-opacity',
            )

            surface.style.removeProperty(
              '--header-blur',
            )

            surface.style.removeProperty(
              'box-shadow',
            )

            content.style.removeProperty('width')

            border.style.removeProperty(
              'stroke-dashoffset',
            )

            border.style.removeProperty('opacity')

            border.setAttribute('rx', '0')
            border.setAttribute('ry', '0')

            divider?.style.removeProperty('opacity')

            gsap.set(shell, {
              clearProps: 'transform',
            })
          }
        },
      )

      return () => media.revert()
    },
    {
      scope: headerRef,
      dependencies: [hasSession],
      revertOnUpdate: true,
    },
  )

  return (
    <header
      ref={headerRef}
      data-oxii-header=""
      className="
        pointer-events-none
        fixed inset-x-0 top-0
        z-50
      "
    >
      <div
        ref={shellRef}
        className="
          relative flex h-16
          w-full items-center
          justify-center
          sm:h-18
        "
      >
        {/* Floating glass surface */}

        <div
          ref={surfaceRef}
          aria-hidden="true"
          className="
            pointer-events-none
            absolute inset-0
            overflow-hidden
          "
        >
          <div
            className="absolute inset-0"
            style={{
              backdropFilter:
                'blur(var(--header-blur, 12px))',
            }}
          />

          <div
            className="
              absolute inset-0
              bg-background
            "
            style={{
              opacity:
                'var(--header-opacity, 0.9)',
            }}
          />

          {/* Animated border */}

          <svg
            width="100%"
            height="100%"
            aria-hidden="true"
            className="
              absolute inset-0
              size-full
            "
          >
            <defs>
              <linearGradient
                id={`oxii-header-${gradientId}`}
                x1="0%"
                y1="0%"
                x2="100%"
                y2="100%"
              >
                <stop
                  offset="0%"
                  stopColor="#FF8A00"
                  stopOpacity="0.8"
                />

                <stop
                  offset="35%"
                  stopColor="#F5B838"
                  stopOpacity="0.5"
                />

                <stop
                  offset="65%"
                  stopColor="#FFCC80"
                  stopOpacity="0.25"
                />

                <stop
                  offset="100%"
                  stopColor="#FF8A00"
                  stopOpacity="0.7"
                />
              </linearGradient>
            </defs>

            <rect
              ref={borderRef}
              x="0"
              y="0"
              width="100%"
              height="100%"
              rx="0"
              ry="0"
              fill="none"
              stroke={`url(#oxii-header-${gradientId})`}
              strokeWidth="2"
              strokeLinecap="round"
              pathLength="1"
              strokeDasharray="1"
              strokeDashoffset="1"
              vectorEffect="non-scaling-stroke"
            />
          </svg>
        </div>

        {/* Navigation layout */}

        <div
          ref={contentRef}
          className="
            pointer-events-auto
            relative z-10
            mx-auto grid h-full
            w-[calc(100%-32px)]
            max-w-7xl
            grid-cols-[auto_1fr_auto]
            items-center
            lg:grid-cols-[1fr_auto_1fr]
          "
        >
          {/* Logo */}

          <Link
            ref={logoRef}
            href="/"
            aria-label="OXII home"
            className="
              relative block
              aspect-[4/1]
              w-[84px] shrink-0
              justify-self-start
              rounded-md
              outline-offset-4
              sm:w-[104px]
            "
          >
            <Image
              src="/logo.png"
              alt="OXII"
              fill
              priority
              sizes="104px"
              className="
                pointer-events-none
                object-contain
                select-none
              "
            />
          </Link>

          {/* Desktop navigation */}

          <nav
            ref={navigationRef}
            aria-label="Main navigation"
            className="
              hidden w-max
              items-center justify-center
              justify-self-center
              gap-5 lg:flex
              xl:gap-8
            "
          >
            {landingLinks.map(({ label, href }) => (
              <a
                key={href}
                href={href}
                data-oxii-nav-link=""
                className="
                  group relative
                  whitespace-nowrap
                  py-3 text-[13px]
                  font-medium
                  tracking-[-0.01em]
                  text-muted-foreground
                  transition-colors duration-300
                  hover:text-foreground
                  focus-visible:text-foreground
                "
              >
                {label}

                <span
                  aria-hidden="true"
                  className="
                    absolute inset-x-0
                    bottom-1.5 h-px
                    origin-left scale-x-0
                    bg-linear-to-r
                    from-brand-amber
                    to-brand-orange
                    transition-transform
                    duration-300
                    group-hover:scale-x-100
                    group-focus-visible:scale-x-100
                  "
                />
              </a>
            ))}
          </nav>

          {/* Right actions always visible */}

          <div
            ref={actionsRef}
            className="
              col-start-3
              flex w-max shrink-0
              items-center justify-end
              justify-self-end
              gap-1.5 sm:gap-3
            "
          >
            <div className="hidden sm:block">
              <ThemeSwitcher />
            </div>

            <div
              aria-hidden="true"
              className="
                hidden h-5 w-px
                bg-border sm:block
              "
            />

            {!hasSession && (
              <Link
                href="/login"
                className="
                  hidden whitespace-nowrap
                  px-1 text-sm font-medium
                  text-muted-foreground
                  transition-colors
                  hover:text-foreground
                  xl:block
                "
              >
                Sign in
              </Link>
            )}

            <Button
              asChild
              className="
                group h-9 rounded-xl
                bg-foreground px-3.5
                text-xs font-medium
                text-background
                shadow-none
                transition-all duration-300
                hover:bg-primary
                hover:text-primary-foreground
                sm:h-10 sm:px-5
                sm:text-sm
              "
            >
              <Link
                href={
                  hasSession
                    ? '/dashboard'
                    : '/login'
                }
              >
                {hasSession
                  ? 'Workspace'
                  : 'Get started'}

                <ArrowUpRight
                  aria-hidden="true"
                  className="
                    hidden size-4
                    transition-transform
                    duration-300
                    group-hover:translate-x-0.5
                    group-hover:-translate-y-0.5
                    sm:block
                  "
                />
              </Link>
            </Button>

            {/* Mobile navigation */}

            <Sheet>
              <SheetTrigger asChild>
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label="Open navigation"
                  className="
                    size-9 shrink-0
                    rounded-xl
                    text-foreground
                    transition-all duration-300
                    hover:bg-card
                    lg:hidden
                  "
                >
                  <Menu className="size-5" />
                </Button>
              </SheetTrigger>

              <SheetContent
                side="right"
                aria-describedby={undefined}
                className="
                  flex w-[min(90vw,380px)]
                  flex-col overflow-y-auto
                  border-border
                  bg-background
                  text-foreground
                "
              >
                <SheetHeader className="px-6 pt-7">
                  <SheetTitle className="text-left">
                    <Image
                      src="/logo.png"
                      alt="OXII"
                      width={112}
                      height={28}
                      className="
                        h-7 w-28
                        object-contain
                      "
                    />
                  </SheetTitle>
                </SheetHeader>

                <nav
                  aria-label="Mobile navigation"
                  className="
                    mt-5 flex flex-col px-6
                  "
                >
                  {landingLinks.map(
                    ({ label, href }) => (
                      <SheetClose
                        key={href}
                        asChild
                      >
                        <a
                          href={href}
                          className="
                            group flex items-center
                            justify-between gap-3
                            border-b border-border
                            py-5 font-heading
                            text-lg font-medium
                            tracking-tight
                            text-muted-foreground
                            transition-colors
                            hover:text-primary
                          "
                        >
                          {label}

                          <ArrowUpRight
                            aria-hidden="true"
                            className="
                              size-5
                              text-muted-foreground/60
                              transition-transform
                              group-hover:-translate-y-0.5
                              group-hover:translate-x-0.5
                            "
                          />
                        </a>
                      </SheetClose>
                    ),
                  )}

                  <div
                    className="
                      flex items-center
                      justify-between py-5
                    "
                  >
                    <span className="text-sm font-medium">
                      Appearance
                    </span>

                    <ThemeSwitcher />
                  </div>

                  <SheetClose asChild>
                    <Link
                      href={
                        hasSession
                          ? '/dashboard'
                          : '/login'
                      }
                      className="
                        inline-flex h-12
                        items-center justify-center
                        gap-2 rounded-xl
                        bg-primary
                        text-sm font-semibold
                        text-primary-foreground
                        transition-colors
                        hover:bg-primary-hover
                      "
                    >
                      {hasSession
                        ? 'Open workspace'
                        : 'Get started'}

                      <ArrowUpRight className="size-4" />
                    </Link>
                  </SheetClose>
                </nav>

                <div className="mt-auto px-6 py-8">
                  <p className="text-xs text-muted-foreground">
                    Your business. Operating smarter.
                  </p>
                </div>
              </SheetContent>
            </Sheet>
          </div>
        </div>

        {/* Initial full-width divider */}

        <div
          ref={dividerRef}
          aria-hidden="true"
          className="
            absolute inset-x-0 bottom-0
            h-px bg-border/75
          "
        />
      </div>
    </header>
  )
}