import { redirect } from 'next/navigation'

import { NotificationPreferencesPage } from '@/features/notifications/components/notification-preferences-page'
import { getSession } from '@/lib/auth/session'

export default async function Page() {
  if (!(await getSession())) {
    redirect('/login?next=%2Fnotifications%2Fpreferences')
  }
  return <NotificationPreferencesPage />
}
