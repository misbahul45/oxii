'use client'

import { gsap } from 'gsap'
import { ScrollTrigger } from 'gsap/dist/ScrollTrigger'
import { useLayoutEffect, useRef, type ReactNode } from 'react'
import { measureLogoJourney, positionLogo } from '../lib/logo-geometry'

const MOTION_QUERY = '(prefers-reduced-motion: no-preference)'

export function LandingMotion({ children }: { children: ReactNode }) {
  const landingRef = useRef<HTMLDivElement>(null)

  useLayoutEffect(() => {
    const landing = landingRef.current
    const hero = landing?.querySelector<HTMLElement>('[data-hero]')
    const source = hero?.querySelector<HTMLElement>('[data-logo-source]')
    const visual = source?.querySelector<HTMLElement>('[data-shared-logo]')
    const image = visual?.querySelector('img')
    const copy = hero?.querySelector<HTMLElement>('[data-hero-copy]')
    const header = landing?.querySelector<HTMLElement>('[data-landing-header]')
    const target = header?.querySelector<HTMLElement>('[data-logo-target]')

    if (!landing || !hero || !source || !visual || !image || !copy || !header || !target) return

    gsap.registerPlugin(ScrollTrigger)
    const media = gsap.matchMedia(landing)
    media.add(MOTION_QUERY, () => {
      const readJourney = () => {
        const { left, top, width, height } = source.getBoundingClientRect()
        return measureLogoJourney(
          { left, top: top + window.scrollY, width, height },
          target.getBoundingClientRect(),
        )
      }
      let journey = readJourney()
      if (!journey) return
      landing.dataset.cinematic = ''

      const render = (progress: number) => {
        if (!journey) return
        const { x, y, scale } = positionLogo(journey, progress)
        visual.style.transform = `translate3d(${x}px, ${y}px, 0) scale(${scale})`
        header.inert = progress < 0.95
        copy.inert = progress >= 0.46
      }

      visual.style.width = `${journey.source.width}px`
      const timeline = gsap
        .timeline({ paused: true, defaults: { ease: 'none' } })
        .fromTo(
          copy,
          { autoAlpha: 1, y: 0 },
          { autoAlpha: 0, y: 68, duration: 0.47, ease: 'power2.out' },
          0.06,
        )
        .to(header, { autoAlpha: 1, duration: 0.68 }, 0.32)

      const transition = ScrollTrigger.create({
        trigger: hero,
        animation: timeline,
        start: 0,
        end: () => Math.round(hero.clientHeight * 0.64),
        scrub: true,
        onUpdate: ({ progress }) => render(progress),
        onRefresh: ({ progress }) => {
          const measured = readJourney()
          if (!measured) return
          journey = measured
          visual.style.width = `${journey.source.width}px`
          render(progress)
        },
      })
      transition.refresh()
      render(transition.progress)
      if (transition.progress === 0) landing.dataset.heroEntrance = ''

      for (const element of landing.querySelectorAll<HTMLElement>('[data-landing-reveal]')) {
        gsap.from(element, {
          y: 20,
          duration: 0.6,
          ease: 'power3.out',
          immediateRender: false,
          scrollTrigger: { trigger: element, start: 'top 91%', once: true },
        })
      }

      const borders = landing.querySelectorAll<HTMLElement>('[data-landing-border]')
      for (const border of borders) {
        ScrollTrigger.create({
          trigger: border,
          start: 'top 86%',
          once: true,
          onEnter: () => {
            border.dataset.borderSweep = ''
          },
        })
      }

      let frame = 0
      function scheduleRefresh() {
        cancelAnimationFrame(frame)
        frame = requestAnimationFrame(() => ScrollTrigger.refresh())
      }

      const resize = new ResizeObserver(() => transition.refresh())
      for (const element of [hero, source, target]) resize.observe(element)
      image.addEventListener('load', scheduleRefresh)
      document.fonts.addEventListener('loadingdone', scheduleRefresh)
      window.addEventListener('pageshow', scheduleRefresh)

      return () => {
        cancelAnimationFrame(frame)
        resize.disconnect()
        image.removeEventListener('load', scheduleRefresh)
        document.fonts.removeEventListener('loadingdone', scheduleRefresh)
        window.removeEventListener('pageshow', scheduleRefresh)
        visual.style.removeProperty('width')
        visual.style.removeProperty('transform')
        header.inert = false
        copy.inert = false
        delete landing.dataset.cinematic
        delete landing.dataset.heroEntrance
        for (const border of borders) delete border.dataset.borderSweep
      }
    })

    return () => media.revert()
  }, [])

  return (
    <div id="top" className="landing" data-landing="" ref={landingRef}>
      {children}
    </div>
  )
}
