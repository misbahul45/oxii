'use client'

import { useQuery } from '@tanstack/react-query'
import {
  ArrowUpRight,
  Bell,
  ChartNoAxesCombined,
  ChevronDown,
  ChevronRight,
  ChevronsUpDown,
  FolderOpen,
  House,
  ListChecks,
  Menu,
  MessagesSquare,
  Package,
  Plus,
  Search,
  SlidersHorizontal,
  Sparkles,
  Store,
  TrendingUp,
  type LucideIcon,
} from 'lucide-react'
import Image from 'next/image'
import Link from 'next/link'
import { usePathname, useRouter } from 'next/navigation'
import { useHydrated } from '@/hooks/use-hydrated'
import { useState, type ReactNode } from 'react'

import {
  Command,
  CommandEmpty,
  CommandInput,
  CommandItem,
  CommandList,
} from '@/components/ui/command'
import { Dialog, DialogContent, DialogTitle } from '@/components/ui/dialog'
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from '@/components/ui/sheet'
import { fetchSessionUser } from '@/features/auth/api/auth.api'
import { useCurrentWorkspace } from '@/features/workspace/hooks/use-workspace'
import { canAccessWorkspaceLibrary } from '@/lib/workspace-access'

type Section = { title: string; icon: LucideIcon; links: [string, string][] }

const sections: Section[] = [
  {
    title: 'Beranda',
    icon: House,
    links: [
      ['Ringkasan', '/dashboard'],
      ['Ringkasan penjualan', '/command-center'],
      ['Pemberitahuan', '/notifications'],
    ],
  },
  {
    title: 'Copilot',
    icon: Sparkles,
    links: [
      ['Tanya Copilot', '/copilot'],
      ['Standar Bisnis', '/memory'],
    ],
  },
  {
    title: 'Pertumbuhan',
    icon: TrendingUp,
    links: [
      ['Strategi', '/strategy'],
      ['Harga pasar', '/market-intelligence'],
      ['Kampanye', '/marketing'],
      ['Kotak masuk', '/inbox'],
      ['Pelanggan', '/customers'],
    ],
  },
  {
    title: 'Operasional',
    icon: Package,
    links: [
      ['Daftar tugas', '/jobs'],
      ['Orkestrasi', '/orchestrator'],
      ['Katalog produk', '/catalog'],
      ['Persediaan', '/inventory'],
      ['Pembelian', '/procurement'],
      ['Penjualan', '/sales'],
      ['Keuangan', '/finance'],
      ['Pindai nota', '/multimodal'],
      ['Impor produk', '/import-sync'],
    ],
  },
  {
    title: 'Analisis',
    icon: ChartNoAxesCombined,
    links: [
      ['Sinyal usaha', '/proactive-intelligence'],
      ['Analitik', '/analytics'],
      ['Potret usaha', '/digital-twin'],
      ['Simulasi harga', '/sandbox'],
    ],
  },
  {
    title: 'Tindakan',
    icon: ListChecks,
    links: [
      ['Pusat tindakan', '/action-center'],
      ['Persetujuan', '/decisions'],
      ['Eksekusi', '/execution'],
      ['Hasil tindakan', '/outcome'],
    ],
  },
  {
    title: 'Pustaka',
    icon: FolderOpen,
    links: [
      ['Pengetahuan', '/knowledge'],
      ['Graf pengetahuan', '/knowledge-graph'],
    ],
  },
  {
    title: 'Pengaturan',
    icon: SlidersHorizontal,
    links: [
      ['Preferensi', '/personalization'],
      ['Ruang usaha', '/workspace'],
      ['Profil usaha', '/onboarding'],
      ['Kebijakan', '/policy'],
      ['Langganan', '/billing'],
      ['Pemakaian AI', '/billing/limits'],
      ['Koneksi katalog', '/integrations'],
      ['Dukungan', '/support'],
      ['Pengaturan akun', '/settings'],
      ['Keamanan', '/account/security'],
    ],
  },
]

function Navigation({
  items,
  pathname,
  account,
  location,
  close,
}: {
  items: Section[]
  pathname: string
  account: string
  location: string
  close: () => void
}) {
  const active = (url: string) => pathname === url || pathname.startsWith(url + '/')
  const hydrated = useHydrated()
  const [expanded, setExpanded] = useState(
    sections.find((section) => section.links.some(([, url]) => active(url)))?.title,
  )
  return (
    <nav
      aria-label="Navigasi utama"
      className="oxii-navigation flex h-full flex-col overflow-y-auto bg-sidebar px-4 pb-5 text-sm text-sidebar-foreground [&_svg]:shrink-0 [&_svg]:stroke-[1.65]"
    >
      <Link
        href="/dashboard"
        onClick={close}
        className="flex h-[84px] w-fit shrink-0 items-center rounded-md outline-offset-4"
      >
        <span className="relative block aspect-[4/1] w-[84px] sm:w-[104px]">
          <Image
            src="/logo.png"
            alt="OXII"
            fill
            priority
            sizes="104px"
            className="pointer-events-none object-contain select-none"
          />
        </span>
      </Link>
      <div className="flex-1 pt-2">
        {items.map(({ title, icon: Icon, links }) => {
          const open = expanded === title
          return (
            <div key={title} className="mb-1">
              <button
                type="button"
                disabled={!hydrated}
                aria-expanded={open}
                onClick={() => setExpanded(open ? undefined : title)}
                className="flex h-[42px] w-full items-center gap-3 rounded-md px-2.5 font-medium hover:bg-sidebar-accent aria-expanded:font-bold"
              >
                <Icon size={19} />
                {title}
                {open ? (
                  <ChevronDown size={16} className="ml-auto" />
                ) : (
                  <ChevronRight size={16} className="ml-auto" />
                )}
              </button>
              {open && (
                <div className="mt-1 ml-[18px] space-y-0.5 border-l border-sidebar-border pr-[19px] pl-2.5">
                  {links.map(([label, url]) => (
                    <Link
                      key={url}
                      href={url}
                      onClick={close}
                      aria-current={active(url) ? 'page' : undefined}
                      className="flex min-h-[34px] items-center gap-2.5 rounded-sm px-3 text-[13px] text-white/90 hover:bg-sidebar-accent aria-[current=page]:bg-sidebar-accent aria-[current=page]:font-semibold aria-[current=page]:text-white"
                    >
                      {active(url) && <span className="size-1.5 rounded-full bg-brand-orange" />}
                      {label}
                    </Link>
                  ))}
                </div>
              )}
            </div>
          )
        })}
        <div className="mt-4 border-t border-sidebar-border pt-1">
          <Link
            href="/copilot"
            onClick={close}
            className="flex h-10 items-center gap-3 rounded-md px-2.5 hover:bg-sidebar-accent"
          >
            <MessagesSquare size={19} />
            Percakapan
            <ArrowUpRight className="ml-auto" size={16} />
          </Link>
        </div>
      </div>
      <Link
        href="/account/security"
        onClick={close}
        className="flex shrink-0 items-center gap-2.5 border-t border-sidebar-border px-1.5 pt-4"
      >
        <span className="grid size-9 shrink-0 place-items-center rounded-full bg-white font-semibold text-sidebar">
          {account.slice(0, 2).toUpperCase()}
        </span>
        <span className="min-w-0 flex-1">
          <strong className="block truncate text-[15px]">{account}</strong>
          <span className="block truncate text-xs leading-5 text-white/90">{location}</span>
        </span>
        <ChevronsUpDown size={18} />
      </Link>
    </nav>
  )
}

export function WorkspaceShell({ children }: { children: ReactNode }) {
  const pathname = usePathname()
  if (/^\/(settings|team)(\/|$)/.test(pathname)) return children
  return <WorkspaceFrame pathname={pathname}>{children}</WorkspaceFrame>
}

function WorkspaceFrame({ children, pathname }: { children: ReactNode; pathname: string }) {
  const router = useRouter()
  const [mobile, setMobile] = useState(false)
  const [search, setSearch] = useState(false)
  const { data: workspace } = useCurrentWorkspace()
  const { data: user } = useQuery({
    queryKey: ['auth-session-user'],
    queryFn: fetchSessionUser,
    retry: false,
  })
  const library = canAccessWorkspaceLibrary(workspace)
  const items = sections.map((section) => ({
    ...section,
    links: section.links.filter(([, url]) => url !== '/knowledge' || library),
  }))
  const navigation = (
    <Navigation
      key={pathname}
      items={items}
      pathname={pathname}
      account={user?.email.split('@')[0] || 'Akun saya'}
      location={workspace?.name || 'Pengaturan akun'}
      close={() => setMobile(false)}
    />
  )
  return (
    <div className="oxii-shell flex min-h-dvh">
      <div className="sticky top-0 hidden h-dvh w-[248px] shrink-0 lg:block">{navigation}</div>
      <div className="oxii-content flex min-w-0 flex-1 flex-col">
        <header className="flex h-16 shrink-0 items-center gap-3 border-b bg-background px-4 text-sm font-semibold lg:h-[76px] lg:gap-5 lg:px-8 [&_svg]:shrink-0 [&_svg]:stroke-[1.65]">
          <Sheet open={mobile} onOpenChange={setMobile}>
            <SheetTrigger aria-label="Buka navigasi" className="p-1 lg:hidden">
              <Menu size={22} />
            </SheetTrigger>
            <SheetContent
              side="left"
              className="w-[276px] gap-0 border-none p-0 [&>button]:text-white"
            >
              <SheetTitle className="sr-only">Menu OXII</SheetTitle>
              {navigation}
            </SheetContent>
          </Sheet>
          <Link href="/workspace" className="mr-auto flex min-w-0 items-center gap-3 text-base">
            <Store size={19} className="hidden text-muted-foreground sm:block" />
            <span className="truncate">{workspace?.name || 'Ruang usaha'}</span>
            <ChevronDown size={16} />
          </Link>
          <button
            type="button"
            aria-label="Cari menu"
            onClick={() => setSearch(true)}
            className="flex h-11 items-center gap-2 rounded-md font-normal text-muted-foreground md:w-[190px] md:bg-muted md:px-3"
          >
            <Search size={18} />
            <span className="hidden md:inline">Cari menu</span>
          </button>
          <Link href="/action-center" className="hidden items-center gap-2 sm:flex">
            <ListChecks size={18} />
            Tindakan
          </Link>
          <Link href="/notifications/activity" aria-label="Buka pemberitahuan" className="p-1">
            <Bell size={19} />
          </Link>
          <Link href="/copilot" aria-label="Buka Copilot" className="p-1">
            <Sparkles size={20} />
          </Link>
          {library && (
            <Link
              href="/knowledge"
              className="hidden h-[46px] items-center gap-2 rounded-md border px-4 text-base sm:flex"
            >
              <Plus size={19} />
              Catat
            </Link>
          )}
        </header>
        <Dialog open={search} onOpenChange={setSearch}>
          <DialogContent className="gap-0 p-2" aria-describedby={undefined}>
            <DialogTitle className="sr-only">Cari menu</DialogTitle>
            <Command>
              <CommandInput placeholder="Cari menu usaha…" />
              <CommandList>
                <CommandEmpty>Menu tidak ditemukan.</CommandEmpty>
                {items.flatMap(({ links }) =>
                  links.map(([label, url]) => (
                    <CommandItem
                      key={url}
                      onSelect={() => {
                        setSearch(false)
                        router.push(url)
                      }}
                    >
                      {label}
                    </CommandItem>
                  )),
                )}
              </CommandList>
            </Command>
          </DialogContent>
        </Dialog>
        {children}
      </div>
    </div>
  )
}
