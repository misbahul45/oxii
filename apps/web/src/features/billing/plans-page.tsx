'use client'

import { useRef, useState } from 'react'
import { useInfiniteQuery, useQuery } from '@tanstack/react-query'
import {
  ArrowLeftRight,
  ChevronRight,
  Layers,
  Menu,
  PanelsTopLeft,
  ShieldCheck,
} from 'lucide-react'
import Image from 'next/image'
import Link from 'next/link'
import { ThemeSwitcher } from '@/components/shared/theme-switcher'
import { Button } from '@/components/ui/button'
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetTitle,
  SheetTrigger,
} from '@/components/ui/sheet'
import { SignOutButton } from '@/features/auth/components/sign-out-button'
import { bffRequest } from '@/lib/api/bff-client'
import { Archive, Catalog, Comparison, VersionDetails } from './display'
import { Editor } from './editor'
import { catalogSchema, historySchema, toPlan, toRevision, type Plan, type Revision } from './plans'

const pages = {
  catalog: {
    name: 'Plan catalog',
    heading: 'Subscription plans',
    description: 'Manage monthly prices, feature access and usage limits.',
  },
  compare: {
    name: 'Comparison',
    heading: 'Compare plans',
    description: 'Review the current price and limits for each plan.',
  },
  history: {
    name: 'Version history',
    heading: 'Version history',
    description: 'Inspect previous prices, scheduled changes and the reasons behind each revision.',
  },
}
type Page = keyof typeof pages
type Overlay = { plan: Plan; revision?: Revision }

export function PlansPage({ email, accountId }: { email: string; accountId: string }) {
  const [code, setCode] = useState('PROFESSIONAL')
  const [page, setPage] = useState<Page>('catalog')
  const [drawer, setDrawer] = useState(false)
  const [overlay, setOverlay] = useState<Overlay>()
  const [notice, setNotice] = useState('')
  const opener = useRef<HTMLElement | null>(null)
  const catalog = useQuery({
    queryKey: ['plans', accountId],
    queryFn: async () => catalogSchema.parse(await bffRequest('/bff/plans')).items.map(toPlan),
    gcTime: 0,
    refetchOnWindowFocus: 'always',
    refetchInterval: ({ state }) => {
      const next = state.data
        ?.flatMap((p) => p.versions.slice(1))
        .map((v) => Date.parse(v.effectiveAt))
      if (!next?.length) return false
      return Math.max(1000, Math.min(86_400_000, Math.min(...next) - Date.now() + 100))
    },
  })
  const plans = catalog.data ?? []
  const selected = plans.find((p) => p.code === code) ?? plans[0]
  const planId = selected?.plan_id
  const history = useInfiniteQuery({
    queryKey: ['plan-versions', accountId, planId, selected?.versions.at(-1)?.version],
    enabled: !!planId && page !== 'compare' && !catalog.isError,
    gcTime: 0,
    initialPageParam: 0,
    queryFn: async ({ pageParam }) => {
      const cursor = pageParam ? `?before_version=${pageParam}` : ''
      const data = await bffRequest(`/bff/plans/${planId}/versions${cursor}`)
      return historySchema.parse(data).items.map(toRevision)
    },
    getNextPageParam: (items) => {
      const last = items.at(-1)
      return last && last.version > 1 && items.length === 20 ? last.version : undefined
    },
  })
  const versions = history.data?.pages.flat().reverse()
  const plan = selected && versions?.length ? { ...selected, versions } : selected

  function navigate(next: Page) {
    setDrawer(false)
    setPage(next)
    setNotice('')
    window.scrollTo({ top: 0, behavior: 'instant' })
  }
  function open(plan: Plan, revision?: Revision) {
    opener.current = document.activeElement as HTMLElement
    setOverlay({ plan, revision })
  }
  function close() {
    setOverlay(undefined)
    requestAnimationFrame(() => {
      if (opener.current?.isConnected && !opener.current.matches(':disabled')) {
        opener.current.focus({ preventScroll: true })
      } else document.getElementById('page-title')?.focus()
    })
  }
  function refresh(message: string) {
    close()
    setNotice(message)
    void catalog.refetch()
    void history.refetch()
  }
  const links = (
    <div className="oxii-navigation flex min-h-0 w-full flex-1 flex-col overflow-y-auto bg-sidebar p-4 text-sidebar-foreground">
      <div className="mb-10 flex h-12 items-center px-2">
        <Image src="/logo.png" alt="OXII" width={100} height={40} className="h-auto w-[100px]" />
      </div>
      <nav aria-label="Administration">
        <div className="flex h-11 items-center gap-3 px-3 font-semibold">
          <Layers aria-hidden="true" className="size-[18px]" />
          Plans
        </div>
        <div className="mt-1 ml-5 space-y-1 border-l border-sidebar-border pl-2">
          {(['catalog', 'compare', 'history'] as const).map((id) => (
            <button
              key={id}
              aria-current={page === id ? 'page' : undefined}
              onClick={() => navigate(id)}
              className={`flex min-h-10 w-full items-center gap-2.5 rounded-md px-3 py-2 text-left text-[13px] hover:bg-sidebar-accent ${page === id ? 'bg-sidebar-accent font-semibold' : 'text-sidebar-foreground/85'}`}
            >
              <span className={`size-1.5 rounded-full ${page === id ? 'bg-primary' : ''}`} />
              {pages[id].name}
            </button>
          ))}
        </div>
        <div className="mt-5 space-y-1 border-t border-sidebar-border pt-4">
          {(
            [
              ['/admin/accounts', 'Akun pengguna'],
              ['/admin/adjustments', 'Koreksi langganan'],
              ['/admin/tickets', 'Tiket dukungan'],
              ['/administration', 'Akses dukungan'],
            ] as const
          ).map(([href, label]) => (
            <Link
              key={href}
              href={href}
              className="flex min-h-11 items-center rounded-md px-3 text-sm hover:bg-sidebar-accent"
            >
              {label}
            </Link>
          ))}
        </div>
      </nav>
      <div className="mt-auto border-t border-sidebar-border px-2 pt-5 pb-2">
        <div className="truncate font-semibold">{email}</div>
        <div className="mt-1 text-xs text-sidebar-foreground/75">Platform admin</div>
      </div>
    </div>
  )
  return (
    <div className="oxii-shell flex min-h-dvh bg-background text-sm text-foreground">
      <aside className="sticky top-0 hidden h-dvh w-[224px] shrink-0 lg:flex xl:w-[240px]">
        {links}
      </aside>
      <div className="oxii-content min-w-0 flex-1">
        <header className="flex h-[68px] items-center justify-between border-b px-3 sm:px-6 lg:px-[3.1vw]">
          <div className="flex items-center gap-2 font-medium">
            <Sheet open={drawer} onOpenChange={setDrawer}>
              <SheetTrigger asChild>
                <Button
                  aria-label="Open navigation"
                  size="icon"
                  variant="ghost"
                  className="lg:hidden"
                >
                  <Menu />
                </Button>
              </SheetTrigger>
              <SheetContent
                side="left"
                className="w-[min(84vw,288px)] border-0 p-0 [&>button]:text-white"
              >
                <SheetTitle className="sr-only">Admin navigation</SheetTitle>
                <SheetDescription className="sr-only">
                  Browse plans or review versions.
                </SheetDescription>
                {links}
              </SheetContent>
            </Sheet>
            <ShieldCheck aria-hidden="true" className="hidden size-[18px] sm:block" />
            <span className="hidden text-muted-foreground sm:inline">Administration</span>
            <ChevronRight
              aria-hidden="true"
              className="hidden size-4 text-muted-foreground sm:block"
            />
            Plans
          </div>
          <div className="flex items-center gap-2">
            <SignOutButton />
            <ThemeSwitcher />
          </div>
        </header>
        <main className="mx-auto max-w-[1360px]">
          <div className="mb-6 flex flex-wrap items-center justify-between gap-3 sm:mb-7">
            <div>
              <h1 className="type-page-heading outline-none" id="page-title" tabIndex={-1}>
                {pages[page].heading}
              </h1>
              <p className="mt-1.5 leading-5 text-muted-foreground">{pages[page].description}</p>
            </div>
            {page === 'catalog' ? (
              <Button variant="outline" className="h-10" onClick={() => navigate('compare')}>
                <ArrowLeftRight /> Compare plans
              </Button>
            ) : (
              <Button variant="outline" className="h-10" onClick={() => navigate('catalog')}>
                <PanelsTopLeft /> Back to plans
              </Button>
            )}
          </div>
          {notice && (
            <p role="status" className="mb-4 rounded-lg border bg-muted p-3">
              {notice}
            </p>
          )}
          {catalog.isError ? (
            <div role="alert">
              Could not load plans. Check your access and connection.{' '}
              <Button variant="outline" onClick={() => catalog.refetch()}>
                Retry
              </Button>
            </div>
          ) : !plan ? (
            <p role="status">{catalog.isPending ? 'Loading plans…' : 'No plans are available.'}</p>
          ) : (
            <>
              {page === 'catalog' && (
                <Catalog
                  plans={plans}
                  plan={plan}
                  select={(p) => {
                    setCode(p.code)
                    setNotice('')
                  }}
                  edit={() => open(plan)}
                  history={() => navigate('history')}
                  openVersion={open}
                />
              )}
              {page === 'compare' && (
                <Comparison
                  plans={plans}
                  select={(p) => {
                    setCode(p.code)
                    navigate('catalog')
                  }}
                />
              )}
              {page === 'history' && (
                <Archive
                  plans={plans}
                  plan={plan}
                  select={(p) => setCode(p.code)}
                  openVersion={open}
                />
              )}
              {page !== 'compare' && history.isError && (
                <div role="alert" className="mt-4">
                  Could not load the full history.{' '}
                  <Button variant="outline" onClick={() => history.refetch()}>
                    Retry
                  </Button>
                </div>
              )}
              {page === 'history' && history.hasNextPage && (
                <Button
                  className="mt-4"
                  variant="outline"
                  disabled={history.isFetching}
                  onClick={() => history.fetchNextPage()}
                >
                  Load older versions
                </Button>
              )}
            </>
          )}
        </main>
      </div>
      {overlay &&
        (overlay.revision ? (
          <VersionDetails plan={overlay.plan} revision={overlay.revision} close={close} />
        ) : (
          <Editor
            plan={overlay.plan}
            close={close}
            reload={() =>
              refresh('The plan changed. Review the latest terms before editing again.')
            }
            apply={(revision) =>
              refresh(`${revision.plan.name} version ${revision.version} saved.`)
            }
          />
        ))}
    </div>
  )
}
