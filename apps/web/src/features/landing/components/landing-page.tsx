import { ArrowUpRight } from 'lucide-react'
import Link from 'next/link'
import { Button } from '@/components/ui/button'
import { SignOutButton } from '@/features/auth/components/sign-out-button'
import { landingLinks } from '../lib/landing-links'
import { HeroSection } from './hero-section'
import { LandingHeader } from './landing-header'
import { LandingMotion } from './landing-motion'
import { ProductStory } from './product-story'
import '../landing.css'

export function LandingPage({ hasSession }: { hasSession: boolean }) {
  return (
    <LandingMotion>
      <a className="landing-skip" href="#main-content">
        Skip to content
      </a>
      <LandingHeader hasSession={hasSession} />
      <main id="main-content" tabIndex={-1}>
        <HeroSection hasSession={hasSession} />
        <ProductStory />
        <section className="landing-conversion" aria-labelledby="conversion-title">
          <div className="landing-shell">
            <div className="landing-border landing-conversion-inner" data-landing-border="">
              <div className="landing-section-copy" data-landing-reveal="">
                <h2 className="landing-title" id="conversion-title">
                  Put your next task to work.
                </h2>
                <p>
                  Open your OXII workspace to submit a task and follow it through to the result.
                </p>
              </div>
              <Button asChild size="lg" className="landing-primary h-12 px-5">
                <Link href={hasSession ? '/dashboard' : '/login'}>
                  {hasSession ? 'Open workspace' : 'Get started'}{' '}
                  <ArrowUpRight aria-hidden="true" />
                </Link>
              </Button>
            </div>
          </div>
        </section>
      </main>
      <footer className="landing-footer">
        <div className="landing-shell landing-footer-inner">
          <div>
            <a href="#top" className="text-xl font-semibold tracking-tight">
              OXII
            </a>
            <p className="mt-2 text-sm text-muted-foreground">
              A workspace for AI workflow operations.
            </p>
          </div>
          <nav aria-label="Footer" className="flex flex-wrap items-center gap-x-5 gap-y-3 text-sm">
            {landingLinks.map(({ label, href }) => (
              <a key={href} href={href} className="landing-nav-link">
                {label}
              </a>
            ))}
            {hasSession ? (
              <>
                <Link href="/settings" className="landing-nav-link">
                  Settings
                </Link>
                <SignOutButton />
              </>
            ) : (
              <Link href="/login" className="landing-nav-link">
                Sign in
              </Link>
            )}
          </nav>
          <small className="landing-copyright">© OXII</small>
        </div>
      </footer>
    </LandingMotion>
  )
}
