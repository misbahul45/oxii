'use client'

import { useRef, type ReactNode } from 'react'
import { useGSAP } from '@gsap/react'
import { gsap } from 'gsap'
import { ScrollTrigger } from 'gsap/dist/ScrollTrigger'

gsap.registerPlugin(useGSAP, ScrollTrigger)

interface LandingMotionProps {
  children: ReactNode
}

export function LandingMotion({ children }: LandingMotionProps) {
  const rootRef = useRef<HTMLDivElement>(null)

  useGSAP(
    () => {
      const root = rootRef.current

      if (!root) return

      const media = gsap.matchMedia()

      const getElement = <T extends Element>(selector: string) =>
        root.querySelector<T>(selector)

      const getElements = <T extends Element>(selector: string) =>
        Array.from(root.querySelectorAll<T>(selector))

      media.add('(prefers-reduced-motion: no-preference)', () => {
        const hero = getElement<HTMLElement>('[data-hero]')

        const headerSurface = getElement<HTMLElement>('[data-header-surface]')

        const source = getElement<HTMLElement>('[data-logo-source]')

        const target = getElement<HTMLElement>('[data-logo-target]')

        const logo = getElement<HTMLElement>('[data-shared-logo]')

        const progress = getElement<HTMLElement>('[data-scroll-progress]')

        /**
         * Shared logo animation
         */

        if (source && target && logo && hero) {
          const measure = () => {
            const sourceRect = source.getBoundingClientRect()

            const targetRect = target.getBoundingClientRect()

            return {
              x:
                sourceRect.left +
                sourceRect.width / 2 -
                targetRect.left -
                targetRect.width / 2,

              y:
                sourceRect.top +
                window.scrollY +
                sourceRect.height / 2 -
                targetRect.top -
                targetRect.height / 2,

              scale: sourceRect.width / Math.max(targetRect.width, 1),
            }
          }

          const timeline = gsap.timeline({
            defaults: {
              overwrite: 'auto',
            },
            scrollTrigger: {
              trigger: hero,
              start: 'top top',
              end: '+=112',
              scrub: true,
              invalidateOnRefresh: true,
            },
          })

          timeline.fromTo(
            logo,
            {
              x: () => measure().x,
              scale: () => measure().scale,
              transformOrigin: 'center center',
            },
            {
              x: 0,
              scale: 1,
              duration: 0.46,
              ease: 'power1.inOut',
            },
            0,
          )

          timeline.fromTo(
            logo,
            {
              y: () => measure().y,
            },
            {
              y: 0,
              duration: 1,
              ease: 'none',
            },
            0,
          )
        }

        /**
         * Glass header
         */

        if (headerSurface && hero) {
          gsap.fromTo(
            headerSurface,
            {
              opacity: 0,
            },
            {
              opacity: 1,
              ease: 'none',
              scrollTrigger: {
                trigger: hero,
                start: 'top top',
                end: '+=112',
                scrub: true,
              },
            },
          )
        }

        /**
         * Page progress
         */

        if (progress) {
          gsap.fromTo(
            progress,
            {
              scaleX: 0,
            },
            {
              scaleX: 1,
              transformOrigin: 'left center',
              ease: 'none',
              scrollTrigger: {
                trigger: root,
                start: 'top top',
                end: 'bottom bottom',
                scrub: true,
              },
            },
          )
        }

        /**
         * Hero entrance
         */

        const entrance = gsap.timeline({
          defaults: {
            ease: 'power3.out',
          },
        })

        entrance
          .from(
            getElements('[data-header-content]'),
            {
              opacity: 0,
              duration: 0.65,
            },
            0,
          )
          .from(
            getElements('[data-hero-intro]'),
            {
              opacity: 0,
              y: 28,
              duration: 0.85,
              stagger: 0.095,
            },
            0.08,
          )
          .from(
            getElements('[data-orbit-item]'),
            {
              opacity: 0,
              scale: 0.82,
              duration: 0.75,
              stagger: 0.055,
              ease: 'back.out(1.15)',
            },
            0.28,
          )

        /**
         * Individual section reveal
         */

        getElements<HTMLElement>('[data-reveal]').forEach((element) => {
          gsap.from(element, {
            y: 32,
            opacity: 0,
            duration: 0.85,
            ease: 'power3.out',
            scrollTrigger: {
              trigger: element,
              start: 'top 90%',
              once: true,
            },
          })
        })

        /**
         * Staggered elements
         */

        getElements<HTMLElement>('[data-stagger]').forEach((container) => {
          const items = container.querySelectorAll<HTMLElement>('[data-stagger-item]')

          if (!items.length) return

          gsap.from(items, {
            opacity: 0,
            y: 28,
            duration: 0.8,
            stagger: 0.12,
            ease: 'power3.out',
            scrollTrigger: {
              trigger: container,
              start: 'top 87%',
              once: true,
            },
          })
        })

        /**
         * Scroll-driven border drawing
         */

        getElements<SVGRectElement>('[data-border-path]').forEach((path) => {
          const container = path.closest('[data-border]')

          if (!container) return

          gsap.fromTo(
            path,
            {
              strokeDashoffset: 1,
            },
            {
              strokeDashoffset: 0,
              ease: 'none',
              scrollTrigger: {
                trigger: container,
                start: 'top 95%',
                end: 'top 40%',
                scrub: 0.45,
              },
            },
          )
        })

        /**
         * Text highlight
         */

        getElements<HTMLElement>('[data-highlight]').forEach((element) => {
          gsap.fromTo(
            element,
            {
              backgroundSize: '0% 100%',
            },
            {
              backgroundSize: '100% 100%',
              duration: 1.1,
              ease: 'power3.out',
              scrollTrigger: {
                trigger: element,
                start: 'top 88%',
                once: true,
              },
            },
          )
        })

        /**
         * Analytics chart
         */

        getElements<HTMLElement>('[data-chart]').forEach((chart) => {
          const bars = chart.querySelectorAll('[data-bar]')

          if (!bars.length) return

          gsap.from(bars, {
            scaleY: 0,
            transformOrigin: 'center bottom',
            duration: 0.9,
            stagger: 0.055,
            ease: 'power3.out',
            scrollTrigger: {
              trigger: chart,
              start: 'top 87%',
              once: true,
            },
          })
        })

        /**
         * Horizontal divider
         */

        getElements<HTMLElement>('[data-divider]').forEach((divider) => {
          gsap.from(divider, {
            scaleX: 0,
            transformOrigin: 'left center',
            duration: 1.1,
            ease: 'power3.out',
            scrollTrigger: {
              trigger: divider,
              start: 'top 90%',
              once: true,
            },
          })
        })
      })

      /**
       * Desktop-only decoration
       */

      media.add('(min-width: 1280px) and (prefers-reduced-motion: no-preference)', () => {
        const hero = getElement<HTMLElement>('[data-hero]')

        const items = getElements<HTMLElement>('[data-float]')

        const floatingTweens = items.map((element, index) =>
          gsap.to(element, {
            y: index % 2 ? 7 : -7,
            duration: 3.5 + (index % 3) * 0.55,
            delay: index * 0.12,
            repeat: -1,
            yoyo: true,
            ease: 'sine.inOut',
          }),
        )

        if (hero) {
          const visibility = ScrollTrigger.create({
            trigger: hero,
            start: 'top bottom',
            end: 'bottom top',
            onToggle: ({ isActive }) => {
              floatingTweens.forEach((tween) => {
                tween.paused(!isActive)
              })
            },
          })

          floatingTweens.forEach((tween) => {
            tween.paused(!visibility.isActive)
          })
        }

        getElements<HTMLElement>('[data-parallax]').forEach((element) => {
          const speed = Number(element.dataset.parallax ?? 12)

          gsap.fromTo(
            element,
            {
              y: -speed,
            },
            {
              y: speed,
              ease: 'none',
              scrollTrigger: {
                trigger: element.parentElement ?? element,
                start: 'top bottom',
                end: 'bottom top',
                scrub: 0.6,
              },
            },
          )
        })
      })

      let disposed = false

      const refresh = () => {
        if (!disposed) {
          ScrollTrigger.refresh()
        }
      }

      void document.fonts.ready.then(refresh)

      window.addEventListener('load', refresh)

      return () => {
        disposed = true

        window.removeEventListener('load', refresh)

        media.revert()
      }
    },
    {
      scope: rootRef,
    },
  )

  return (
    <div
      ref={rootRef}
      id="top"
      className="
        relative isolate
        min-h-screen overflow-x-clip
        bg-background text-foreground
        antialiased
        [&_section[id]]:scroll-mt-24
      "
    >
      {children}
    </div>
  )
}
