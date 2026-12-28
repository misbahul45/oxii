import { LandingMotion } from './landing-motion'
import { LandingHeader } from './landing-header'
import { HeroSection } from './hero-section'
import { ProductStory } from './product-story'
import { HumanControlSection } from './human-control-section'
import { CustomerSection } from './customer-section'
import { ConversionSection } from './conversion-section'
import { LandingFooter } from './landing-footer'

interface LandingPageProps {
  hasSession: boolean
}

export function LandingPage({ hasSession }: LandingPageProps) {
  return (
    <LandingMotion>
      <a
        href="#main-content"
        className="
          fixed top-3 left-3 z-[100]
          -translate-y-40 rounded-xl
          bg-primary px-5 py-3
          text-sm font-semibold
          text-primary-foreground
          transition-transform
          focus:translate-y-0
        "
      >
        Skip to content
      </a>

      <LandingHeader hasSession={hasSession} />

      <main id="main-content" tabIndex={-1} className="min-w-0 outline-none">
        <HeroSection hasSession={hasSession} />

        <ProductStory />

        <HumanControlSection />

        <CustomerSection />

        <ConversionSection hasSession={hasSession} />
      </main>

      <LandingFooter hasSession={hasSession} />
    </LandingMotion>
  )
}
