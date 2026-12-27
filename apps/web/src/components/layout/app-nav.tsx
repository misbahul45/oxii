'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { useSession } from '@/lib/auth/session'
import { Button } from '@/components/ui/button'

export function AppNav() {
  const { user } = useSession()

  useEffect(() => {
    if (!user) {
      const router = useRouter()
      router.replace('/login')
    }
  }, [user])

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
        {user.name || user.email}
      </Button>

      <Button
        variant="ghost"
        size="icon"
        aria-label="Sign out"
        onClick={() => {
          window.fetch('/api/auth/logout', { method: 'POST' }).then(() => {
            const router = useRouter()
            router.replace('/login')
          })
        }}
      >
        Sign out
      </Button>
    </div>
  )
}