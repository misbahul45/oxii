import Link from 'next/link'
import Image from 'next/image'
import { redirect } from 'next/navigation'
import type { ReactNode } from 'react'
import { getSession } from '@/lib/auth/session'
import { SignOutButton } from '@/features/auth/components/sign-out-button'

export default async function AdministrationLayout({ children }: { children: ReactNode }) {
  const session = await getSession()
  if (!session) redirect('/login')
  if (session.role !== 'ADMIN') redirect('/dashboard')
  return (
    <div className="oxii-shell min-h-dvh bg-background text-foreground lg:flex">
      <aside className="oxii-navigation flex flex-col gap-4 bg-sidebar p-4 text-sidebar-foreground lg:sticky lg:top-0 lg:h-dvh lg:w-[248px] lg:shrink-0 lg:gap-8">
        <Image
          src="/logo.png"
          width={100}
          height={40}
          alt="OXII"
          className="mx-2 h-auto w-[100px]"
        />
        <nav aria-label="Administrasi" className="flex gap-1 overflow-auto lg:flex-col">
          {(
            [
              ['/admin/plans', 'Paket'],
              ['/admin/accounts', 'Akun pengguna'],
              ['/admin/adjustments', 'Koreksi langganan'],
              ['/admin/tickets', 'Tiket dukungan'],
              ['/administration', 'Akses dukungan'],
            ] as const
          ).map(([path, label]) => (
            <Link
              key={path}
              href={path}
              className="rounded-lg px-3 py-2.5 text-sm font-medium whitespace-nowrap hover:bg-sidebar-accent"
            >
              {label}
            </Link>
          ))}
        </nav>
        <div className="mt-auto flex items-center justify-between gap-3 border-t border-sidebar-border pt-4">
          <span className="truncate text-sm">{session.email}</span>
          <SignOutButton />
        </div>
      </aside>
      <div className="min-w-0 flex-1">{children}</div>
    </div>
  )
}
