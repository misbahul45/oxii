import type { Metadata } from 'next'
import { LandingPage } from '@/features/landing/components/landing-page'
import { getLandingAction } from '@/features/landing/lib/landing-links'
import { getSession } from '@/lib/auth/session'

const description =
  'OXII brings business tasks, AI workflow execution, and reviewable job history into one workspace.'

export const metadata: Metadata = {
  title: { absolute: 'OXII | AI Workflow Operations' },
  description,
  openGraph: {
    title: 'OXII | AI Workflow Operations',
    description,
    type: 'website',
    siteName: 'OXII',
  },
  twitter: { title: 'OXII | AI Workflow Operations', description, card: 'summary' },
}

export default async function PublicPage() {
  const session = await getSession()
  const action = getLandingAction(Boolean(session), process.env.OXII_LANDING_REGISTRATION_ENABLED)
  return <LandingPage action={action} />
}
