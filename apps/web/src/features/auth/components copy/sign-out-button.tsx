'use client'

import { Button } from '@/components/ui/button'
import { useLogout } from '@/features/auth/hooks/use-auth'

export function SignOutButton() {
  const logout = useLogout()

  return (
    <Button variant="ghost" size="sm" onClick={() => logout.mutate()} disabled={logout.isPending}>
      Sign out
    </Button>
  )
}
