'use client'

import { useId, useRef } from 'react'

import { gsap } from 'gsap'
import { useGSAP } from '@gsap/react'
import { ScrollTrigger } from 'gsap/dist/ScrollTrigger'

import type { IconType } from 'react-icons'

import {
  SiFacebook,
  SiGoogledrive,
  SiGooglesheets,
  SiInstagram,
  SiShopee,
  SiTiktok,
  SiWhatsapp,
} from 'react-icons/si'

import { FaFileExcel } from 'react-icons/fa6'

import { cn } from '@/lib/utils'

gsap.registerPlugin(useGSAP, ScrollTrigger)

interface Integration {
  name: string
  icon: IconType
  color: string
  surface: string
  glow: string
}

const integrations: Integration[] = [
  {
    name: 'Google Sheets',
    icon: SiGooglesheets,
    color: 'text-[#15803D] dark:text-[#4ADE80]',
    surface: 'bg-[#DCFCE7] dark:bg-[#123D28]',
    glow: 'rgba(34,197,94,0.28)',
  },
  {
    name: 'Shopee',
    icon: SiShopee,
    color: 'text-[#EE4D2D] dark:text-[#FB923C]',
    surface: 'bg-[#FFEDD5] dark:bg-[#482419]',
    glow: 'rgba(249,115,22,0.28)',
  },
  {
    name: 'Instagram',
    icon: SiInstagram,
    color: 'text-[#DB2777] dark:text-[#F472B6]',
    surface: 'bg-[#FCE7F3] dark:bg-[#431C34]',
    glow: 'rgba(236,72,153,0.28)',
  },
  {
    name: 'WhatsApp',
    icon: SiWhatsapp,
    color: 'text-[#15803D] dark:text-[#4ADE80]',
    surface: 'bg-[#DCFCE7] dark:bg-[#153C28]',
    glow: 'rgba(34,197,94,0.28)',
  },
  {
    name: 'Facebook',
    icon: SiFacebook,
    color: 'text-[#1877F2] dark:text-[#60A5FA]',
    surface: 'bg-[#DBEAFE] dark:bg-[#192D4A]',
    glow: 'rgba(59,130,246,0.28)',
  },
  {
    name: 'Google Drive',
    icon: SiGoogledrive,
    color: 'text-[#2563EB] dark:text-[#93C5FD]',
    surface: 'bg-[#DBEAFE] dark:bg-[#1E2D54]',
    glow: 'rgba(37,99,235,0.28)',
  },
  {
    name: 'TikTok',
    icon: SiTiktok,
    color: 'text-[#111827] dark:text-[#67E8F9]',
    surface: 'bg-[#CFFAFE] dark:bg-[#15363C]',
    glow: 'rgba(34,211,238,0.25)',
  },
  {
    name: 'Excel',
    icon: FaFileExcel,
    color: 'text-[#166534] dark:text-[#86EFAC]',
    surface: 'bg-[#D1FAE5] dark:bg-[#14392D]',
    glow: 'rgba(16,185,129,0.28)',
  },
]

const stars = Array.from({ length: 90 }, (_, index) => ({
  id: index,
  x: (index * 37 + 17) % 100,
  y: (index * 53 + 23) % 100,
  size: index % 8 === 0 ? 3 : 1.5,
  opacity: 0.1 + (index % 5) * 0.04,
}))

export function HeroBackground() {
  return (
    <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
      <div className="absolute inset-0 bg-[linear-gradient(to_right,var(--border)_1px,transparent_1px),linear-gradient(to_bottom,var(--border)_1px,transparent_1px)] mask-[radial-gradient(ellipse_at_center,transparent_12%,black_65%,transparent_100%)] bg-size-[72px_72px] bg-center opacity-30 sm:bg-size-[96px_96px]" />

      <div className="absolute top-1/2 left-1/2 h-[68%] w-[78%] -translate-x-1/2 -translate-y-1/2 rounded-full bg-brand-lemon/30 blur-[145px] dark:bg-brand-orange/[0.045]" />

      <div className="absolute top-[12%] left-[8%] size-[28vw] rounded-full bg-brand-peach/20 blur-[140px] dark:bg-brand-amber/[0.035]" />

      <div className="absolute right-[8%] bottom-[8%] size-[28vw] rounded-full bg-brand-orange/[0.06] blur-[140px] dark:bg-brand-orange/[0.035]" />

      {stars.map((star) => (
        <span
          key={star.id}
          className="absolute rounded-full bg-foreground"
          style={{
            left: `${star.x}%`,
            top: `${star.y}%`,
            width: star.size,
            height: star.size,
            opacity: star.opacity,
          }}
        />
      ))}

      <div className="absolute inset-x-0 bottom-0 h-20 bg-linear-to-t from-background to-transparent" />
    </div>
  )
}

export function IntegrationOrbit({ active }: { active: boolean }) {
  const rootRef = useRef<HTMLDivElement>(null)

  const id = useId().replace(/[^a-zA-Z0-9_-]/g, '')

  useGSAP(
    () => {
      const root = rootRef.current

      if (!root) return

      const hero = root.closest<HTMLElement>('[data-oxii-hero]')

      const svg = root.querySelector<SVGSVGElement>('[data-orbit-svg]')

      if (!hero || !svg) return

      const elements = Array.from(root.querySelectorAll<HTMLElement>('[data-orbit-icon]'))

      const icons = elements.map((element, index) => ({
        element,
        index,
        x: gsap.quickSetter(element, 'x', 'px'),
        y: gsap.quickSetter(element, 'y', 'px'),
        opacity: gsap.quickSetter(element, 'opacity'),
      }))

      const createOrbit = (index: 0 | 1) => ({
        index,
        cx: 0,
        cy: 0,
        rx: 0,
        ry: 0,
        duration: index === 0 ? 95 : 76,
        direction: index === 0 ? 1 : -1,
        offset: index === 0 ? -0.32 : 0.45,

        group: root.querySelector<SVGGElement>(`[data-orbit-group="${index}"]`),

        ellipses: Array.from(root.querySelectorAll<SVGEllipseElement>(`[data-ellipse="${index}"]`)),

        trail: root.querySelector<SVGEllipseElement>(`[data-trail="${index}"]`),
      })
      const orbits = [createOrbit(0), createOrbit(1)] as const

      let protectedAreas: {
        left: number
        right: number
        top: number
        bottom: number
      }[] = []

      let elapsed = 0
      let size = 60
      let visible = true
      let double = false

      const motion = window.matchMedia('(prefers-reduced-motion: reduce)')

      const draw = () => {
        icons.forEach((icon) => {
          const orbit = orbits[double && icon.index % 2 === 1 ? 1 : 0]

          const position = double ? Math.floor(icon.index / 2) : icon.index

          const count = double ? 4 : icons.length

          const theta =
            (position / count) * Math.PI * 2 +
            orbit.offset +
            (elapsed / orbit.duration) * Math.PI * 2 * orbit.direction

          const x = orbit.cx + orbit.rx * Math.cos(theta)

          const y = orbit.cy + orbit.ry * Math.sin(theta)

          let opacity = 1

          for (const area of protectedAreas) {
            const dx = Math.max(area.left - x, 0, x - area.right)

            const dy = Math.max(area.top - y, 0, y - area.bottom)

            const distance = Math.max(dx, dy)

            const value = Math.min(1, Math.max(0, (distance - size / 2) / 24))

            opacity = Math.min(opacity, value * value * (3 - 2 * value))
          }

          icon.x(x)
          icon.y(y)
          icon.opacity(opacity)
        })

        orbits.forEach((orbit) => {
          if (!orbit.trail) return

          orbit.trail.style.strokeDashoffset = String(
            -(elapsed / orbit.duration) * 1000 * orbit.direction,
          )
        })
      }

      const measure = () => {
        const width = root.clientWidth
        const height = root.clientHeight

        if (!width || !height) return

        svg.setAttribute('viewBox', `0 0 ${width} ${height}`)

        size = Math.max(28, Math.min(76, width * 0.052, height * 0.095))

        const rx = Math.max(1, width / 2 - size * 0.85)

        const ry = Math.max(1, height / 2 - size * 0.85)

        const radius = Math.min(rx, ry)

        const gap = size * 1.55

        double = width >= 1024 && radius > gap * 2.35

        orbits.forEach((orbit) => {
          const scale = orbit.index === 0 ? 1 : Math.max(0.4, 1 - gap / radius)

          orbit.cx = width / 2
          orbit.cy = height / 2
          orbit.rx = rx * scale
          orbit.ry = ry * scale

          if (orbit.group) {
            orbit.group.style.display = orbit.index === 1 && !double ? 'none' : ''
          }

          orbit.ellipses.forEach((ellipse) => {
            ellipse.setAttribute('cx', String(orbit.cx))

            ellipse.setAttribute('cy', String(orbit.cy))

            ellipse.setAttribute('rx', String(orbit.rx))

            ellipse.setAttribute('ry', String(orbit.ry))
          })
        })

        icons.forEach(({ element }) => {
          element.style.width = `${size}px`
          element.style.height = `${size}px`
        })

        const rect = root.getBoundingClientRect()

        protectedAreas = Array.from(hero.querySelectorAll<HTMLElement>('[data-orbit-protected]'))
          .filter((element) => element.getClientRects().length > 0)
          .map((element) => {
            const box = element.getBoundingClientRect()

            return {
              left: box.left - rect.left - 18,
              right: box.right - rect.left + 18,
              top: box.top - rect.top - 18,
              bottom: box.bottom - rect.top + 18,
            }
          })

        draw()
      }

      gsap.set(elements, {
        xPercent: -50,
        yPercent: -50,
        force3D: true,
      })

      measure()

      gsap.set(root, {
        opacity: 1,
      })

      const tick = (_time: number, deltaTime: number) => {
        if (!visible || motion.matches || document.hidden) {
          return
        }

        elapsed += Math.min(deltaTime, 50) / 1000

        draw()
      }

      gsap.ticker.add(tick)

      const trigger = ScrollTrigger.create({
        trigger: hero,
        start: 'top bottom',
        end: 'bottom top',

        onToggle: ({ isActive }) => {
          visible = isActive
        },
      })

      visible = trigger.isActive

      let frame = 0
      let disposed = false

      const refresh = () => {
        cancelAnimationFrame(frame)

        frame = requestAnimationFrame(() => {
          if (!disposed) measure()
        })
      }

      const observer = new ResizeObserver(refresh)

      observer.observe(root)

      const center = hero.querySelector<HTMLElement>('[data-hero-center]')

      const mutations = new MutationObserver(refresh)

      if (center) {
        observer.observe(center)

        mutations.observe(center, {
          childList: true,
          subtree: true,
        })
      }

      void document.fonts.ready.then(refresh)

      ScrollTrigger.addEventListener('refresh', refresh)

      return () => {
        disposed = true

        cancelAnimationFrame(frame)

        observer.disconnect()
        mutations.disconnect()

        gsap.ticker.remove(tick)

        ScrollTrigger.removeEventListener('refresh', refresh)
      }
    },
    {
      scope: rootRef,
    },
  )

  return (
    <div
      aria-hidden="true"
      className={cn(
        `pointer-events-none absolute inset-0 transition-opacity duration-700`,
        active ? 'opacity-15' : 'opacity-100',
      )}
    >
      <div ref={rootRef} className="absolute inset-0 overflow-hidden opacity-0">
        <svg
          data-orbit-svg=""
          width="100%"
          height="100%"
          fill="none"
          preserveAspectRatio="none"
          className="absolute inset-0 size-full mask-[radial-gradient(ellipse_at_center,transparent_28%,black_72%)]"
        >
          <defs>
            <linearGradient id={`${id}-orbit`} x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#FF8A00" stopOpacity="0.2" />

              <stop offset="35%" stopColor="#F59E0B" stopOpacity="0.9" />

              <stop offset="70%" stopColor="#8B5CF6" stopOpacity="0.75" />

              <stop offset="100%" stopColor="#3B82F6" stopOpacity="0.2" />
            </linearGradient>
          </defs>

          {[0, 1].map((index) => (
            <g key={index} data-orbit-group={index}>
              <ellipse
                data-ellipse={index}
                stroke="currentColor"
                strokeWidth="1"
                className="text-foreground/[0.075] dark:text-foreground/[0.1]"
                vectorEffect="non-scaling-stroke"
              />

              <ellipse
                data-ellipse={index}
                data-trail={index}
                pathLength="1000"
                stroke={`url(#${id}-orbit)`}
                strokeWidth="1.5"
                strokeDasharray="70 180"
                strokeLinecap="round"
                vectorEffect="non-scaling-stroke"
              />
            </g>
          ))}
        </svg>

        {integrations.map(({ name, icon: Icon, color, surface, glow }) => (
          <div
            key={name}
            data-orbit-icon=""
            className="absolute top-0 left-0 will-change-transform"
          >
            <div
              className={cn(
                `grid size-full place-items-center rounded-[25%] border border-foreground/[0.08] dark:border-white/[0.12]`,
                surface,
              )}
              style={{
                boxShadow: `
                    0 8px 28px ${glow},
                    inset 0 1px 0 rgba(255,255,255,0.18)
                  `,
              }}
            >
              <Icon className={cn('size-[54%]', color)} />
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
