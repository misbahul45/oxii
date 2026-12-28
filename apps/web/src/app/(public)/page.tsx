import type { Metadata } from 'next'
import { LandingPage } from '@/features/landing/components/landing-page'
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
  return <LandingPage hasSession={Boolean(session)} />
}
