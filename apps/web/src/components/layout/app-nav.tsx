'use client'

import { useQuery } from '@tanstack/react-query'
import { Button } from '@/components/ui/button'
import { fetchSessionUser } from '@/features/auth/api/auth.api'
import { useLogout } from '@/features/auth/hooks/use-auth'

export function AppNav() {
  const { data: user } = useQuery({ queryKey: ['session'], queryFn: fetchSessionUser, retry: false })
  const logout = useLogout()

  if (!user) {
    return null
  }

  return (
    <div className="flex items-center gap-4">
      <Button
        variant="ghost"
        size="icon"
        aria-label="Open menu"
        className="hidden md:block"
      >
        {user.email}
      </Button>

      <Button
        variant="ghost"
        size="icon"
        aria-label="Sign out"
        onClick={() => logout.mutate()}
        disabled={logout.isPending}
      >
        Sign out
      </Button>
    </div>
  )
}
