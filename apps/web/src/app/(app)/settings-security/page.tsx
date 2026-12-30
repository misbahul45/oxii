import { redirect } from 'next/navigation'

export default function SettingsSecurityRedirectRoute() {
  redirect('/settings/privacy')
}
