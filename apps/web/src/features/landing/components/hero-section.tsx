import { ArrowDown, ArrowUpRight } from 'lucide-react'
import Image from 'next/image'
import Link from 'next/link'
import { Button } from '@/components/ui/button'

export function HeroSection({ hasSession }: { hasSession: boolean }) {
  return (
    <section className="landing-hero" data-hero="" aria-labelledby="hero-title">
      <div className="landing-hero-light" aria-hidden="true" />
      <div className="landing-shell landing-hero-inner">
        <div className="landing-logo-slot landing-logo-source" data-logo-source="">
          <div className="landing-logo-visual" data-shared-logo="">
            <div className="landing-logo-art">
              <Image
                src="/logo.png"
                alt="OXII"
                width={2172}
                height={724}
                sizes="(max-width: 400px) 72vw, (max-width: 768px) 76vw, (max-width: 1240px) 60vw, 750px"
                preload
              />
            </div>
          </div>
        </div>
        <div className="landing-hero-copy" data-hero-copy="">
          <h1 id="hero-title">Your business. Operating smarter.</h1>
          <p>
            Put business tasks, AI workflows, and their results in one workspace. See what ran, what
            changed, and what needs your attention.
          </p>
          <div className="flex flex-wrap items-center justify-center gap-3">
            <Button asChild size="lg" className="landing-primary h-12 px-5">
              <Link href={hasSession ? '/dashboard' : '/login'}>
                {hasSession ? 'Open workspace' : 'Get started'} <ArrowUpRight aria-hidden="true" />
              </Link>
            </Button>
            <Button asChild variant="outline" size="lg" className="landing-secondary h-12 px-5">
              <a href="#product">
                Explore OXII <ArrowDown aria-hidden="true" />
              </a>
            </Button>
          </div>
        </div>
      </div>
    </section>
  )
}
