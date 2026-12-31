import { type LandingAction, landingRoutes } from '../lib/landing-links'
import { LandingMotion } from './landing-motion'
import { LandingHeader } from './landing-header'
import { HeroSection } from './hero-section'
import { ProductStory } from './product-story'
import { HumanControlSection } from './human-control-section'
import { CustomerSection } from './customer-section'
import { ConversionSection } from './conversion-section'
import { LandingFooter } from './landing-footer'

interface LandingPageProps {
  action: LandingAction
}

export function LandingPage({ action }: LandingPageProps) {
  return (
    <LandingMotion>
      <a
        href="#main-content"
        className="fixed top-3 left-3 z-[100] -translate-y-40 rounded-xl bg-primary px-5 py-3 text-sm font-semibold text-primary-foreground transition-transform focus:translate-y-0"
      >
        Skip to content
      </a>

      <LandingHeader action={action} />

      <main id="main-content" tabIndex={-1} className="min-w-0 outline-none">
        <HeroSection action={action} />

        <ProductStory />

        <HumanControlSection />

        <CustomerSection />

        <ConversionSection action={action} />
      </main>

      <LandingFooter hasSession={action?.href === landingRoutes.workspace} />
    </LandingMotion>
  )
}
