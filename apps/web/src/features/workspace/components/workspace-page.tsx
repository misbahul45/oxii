'use client'

import { Loader2, ArrowRightLeft } from 'lucide-react'
import Link from 'next/link'
import { useState, type FormEvent } from 'react'

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'

import {
  useArchiveCurrentWorkspace,
  useCreateBranch,
  useCreateWorkspace,
  useCurrentWorkspace,
  useSelectWorkspace,
  useTransferOwnership,
  useUpdateBranch,
  useUpdateCurrentWorkspace,
  useWorkspaceMembers,
} from '../hooks/use-workspace'
import {
  workspaceBranchBodySchema,
  workspaceCreateBodySchema,
  workspaceIdSchema,
  workspaceSelectBodySchema,
  workspaceUpdateBodySchema,
  type WorkspaceBranchSummary,
  type WorkspaceDetail,
} from '../schemas/workspace.schema'

function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof Error && error.message.trim().length > 0) return error.message
  return fallback
}

function SelectWorkspaceCard({ onError }: { onError: (message: string | null) => void }) {
  const selectMutation = useSelectWorkspace()
  const [slug, setSlug] = useState('')

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    onError(null)
    const parsed = workspaceSelectBodySchema.safeParse({ slug })
    if (!parsed.success) {
      onError(parsed.error.issues[0]?.message ?? 'Slug ruang kerja tidak valid.')
      return
    }
    selectMutation.mutate(
      { body: parsed.data, idempotencyKey: crypto.randomUUID() },
      {
        onSuccess: () => {
          setSlug('')
          onError(null)
        },
        onError: (error) => {
          onError(errorMessage(error, 'Ruang kerja tidak tersedia atau akses telah dicabut.'))
        },
      },
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Pilih ruang kerja berdasarkan slug</CardTitle>
        <CardDescription>
          Masukkan slug ruang kerja yang aktif untuk memindahkan konteks sesi saat ini.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <div className="flex flex-1 flex-col gap-1.5">
            <Label htmlFor="workspace-select-slug">Slug ruang kerja</Label>
            <Input
              id="workspace-select-slug"
              name="slug"
              value={slug}
              onChange={(event) => setSlug(event.target.value)}
              placeholder="contoh: toko-beta"
              autoComplete="off"
              disabled={selectMutation.isPending}
            />
          </div>
          <Button type="submit" disabled={selectMutation.isPending}>
            {selectMutation.isPending ? 'Memilih…' : 'Pilih ruang kerja'}
          </Button>
        </form>
      </CardContent>
    </Card>
  )
}

function ProfileSettingsCard({
  workspace,
  canEdit,
  onError,
}: {
  workspace: WorkspaceDetail
  canEdit: boolean
  onError: (message: string | null) => void
}) {
  const updateMutation = useUpdateCurrentWorkspace()
  const [name, setName] = useState(workspace.name)
  const [timezone, setTimezone] = useState(workspace.timezone)

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    onError(null)
    const parsed = workspaceUpdateBodySchema.safeParse({
      expected_version: workspace.version,
      name,
      timezone,
    })
    if (!parsed.success) {
      onError(parsed.error.issues[0]?.message ?? 'Perubahan profil ruang kerja tidak valid.')
      return
    }
    updateMutation.mutate(
      { body: parsed.data, idempotencyKey: crypto.randomUUID() },
      {
        onError: (error) => {
          onError(errorMessage(error, 'Gagal menyimpan perubahan ruang kerja.'))
        },
      },
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Profil bisnis dan pengaturan</CardTitle>
        <CardDescription>
          Perubahan menggunakan kontrol versi optimistik (versi saat ini {workspace.version}).
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2">
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="workspace-profile-name">Nama ruang kerja</Label>
            <Input
              id="workspace-profile-name"
              value={name}
              onChange={(event) => setName(event.target.value)}
              disabled={!canEdit || updateMutation.isPending}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="workspace-profile-timezone">Zona waktu</Label>
            <Input
              id="workspace-profile-timezone"
              value={timezone}
              onChange={(event) => setTimezone(event.target.value)}
              disabled={!canEdit || updateMutation.isPending}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="workspace-profile-currency">Mata uang</Label>
            <Input id="workspace-profile-currency" value={workspace.currency} disabled />
          </div>
          <div className="flex items-end">
            <Button type="submit" disabled={!canEdit || updateMutation.isPending}>
              {updateMutation.isPending ? 'Menyimpan…' : 'Simpan perubahan'}
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}

function BranchRow({
  branch,
  canEdit,
  onError,
}: {
  branch: WorkspaceBranchSummary
  canEdit: boolean
  onError: (message: string | null) => void
}) {
  const updateBranchMutation = useUpdateBranch()
  const [editing, setEditing] = useState(false)
  const [name, setName] = useState(branch.name)
  const [code, setCode] = useState(branch.code)

  function handleSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    onError(null)
    const parsed = workspaceBranchBodySchema.safeParse({ name, code })
    if (!parsed.success) {
      onError(parsed.error.issues[0]?.message ?? 'Data cabang tidak valid.')
      return
    }
    updateBranchMutation.mutate(
      { branchId: branch.id, body: parsed.data, idempotencyKey: crypto.randomUUID() },
      {
        onSuccess: () => setEditing(false),
        onError: (error) => {
          onError(errorMessage(error, 'Gagal memperbarui cabang.'))
        },
      },
    )
  }

  if (editing) {
    return (
      <li className="rounded-lg border p-3">
        <form onSubmit={handleSave} className="grid gap-3 sm:grid-cols-[1fr_10rem_auto]">
          <Input
            aria-label="Nama cabang"
            value={name}
            onChange={(event) => setName(event.target.value)}
            disabled={updateBranchMutation.isPending}
          />
          <Input
            aria-label="Kode cabang"
            value={code}
            onChange={(event) => setCode(event.target.value)}
            disabled={updateBranchMutation.isPending}
          />
          <div className="flex gap-2">
            <Button type="submit" size="sm" disabled={updateBranchMutation.isPending}>
              Simpan
            </Button>
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => {
                setName(branch.name)
                setCode(branch.code)
                setEditing(false)
              }}
            >
              Batal
            </Button>
          </div>
        </form>
      </li>
    )
  }

  return (
    <li className="flex flex-wrap items-center justify-between gap-2 rounded-lg border p-3">
      <div className="flex flex-col gap-0.5">
        <span className="font-medium">{branch.name}</span>
        <span className="font-mono text-xs text-muted-foreground">{branch.code}</span>
      </div>
      {canEdit ? (
        <Button type="button" variant="outline" size="sm" onClick={() => setEditing(true)}>
          Ubah
        </Button>
      ) : null}
    </li>
  )
}

function BranchesCard({
  branches,
  canEdit,
  onError,
}: {
  branches: WorkspaceBranchSummary[]
  canEdit: boolean
  onError: (message: string | null) => void
}) {
  const createBranchMutation = useCreateBranch()
  const [name, setName] = useState('')
  const [code, setCode] = useState('')

  function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    onError(null)
    const parsed = workspaceBranchBodySchema.safeParse({ name, code })
    if (!parsed.success) {
      onError(parsed.error.issues[0]?.message ?? 'Data cabang baru tidak valid.')
      return
    }
    createBranchMutation.mutate(
      { body: parsed.data, idempotencyKey: crypto.randomUUID() },
      {
        onSuccess: () => {
          setName('')
          setCode('')
        },
        onError: (error) => {
          onError(errorMessage(error, 'Gagal menambahkan cabang baru.'))
        },
      },
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Cabang aktif</CardTitle>
        <CardDescription>Daftar cabang yang terisolasi pada ruang kerja aktif ini.</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        {branches.length === 0 ? (
          <p className="text-sm text-muted-foreground">Belum ada cabang terdaftar.</p>
        ) : (
          <ul className="flex flex-col gap-2">
            {branches.map((branch) => (
              <BranchRow key={branch.id} branch={branch} canEdit={canEdit} onError={onError} />
            ))}
          </ul>
        )}
        {canEdit ? (
          <form
            onSubmit={handleCreate}
            className="grid gap-3 border-t pt-4 sm:grid-cols-[1fr_10rem_auto]"
          >
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="branch-create-name">Nama cabang baru</Label>
              <Input
                id="branch-create-name"
                value={name}
                onChange={(event) => setName(event.target.value)}
                placeholder="Cabang Selatan"
                disabled={createBranchMutation.isPending}
              />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="branch-create-code">Kode cabang</Label>
              <Input
                id="branch-create-code"
                value={code}
                onChange={(event) => setCode(event.target.value)}
                placeholder="SLT-01"
                disabled={createBranchMutation.isPending}
              />
            </div>
            <div className="flex items-end">
              <Button type="submit" disabled={createBranchMutation.isPending}>
                {createBranchMutation.isPending ? 'Menambah…' : 'Tambah cabang'}
              </Button>
            </div>
          </form>
        ) : null}
      </CardContent>
    </Card>
  )
}

function CreateWorkspaceCard({ onError }: { onError: (message: string | null) => void }) {
  const createMutation = useCreateWorkspace()
  const [name, setName] = useState('')
  const [slug, setSlug] = useState('')
  const [timezone, setTimezone] = useState('Asia/Jakarta')

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    onError(null)
    const parsed = workspaceCreateBodySchema.safeParse({
      name,
      slug,
      currency: 'IDR',
      timezone,
      business_hours: {},
    })
    if (!parsed.success) {
      onError(parsed.error.issues[0]?.message ?? 'Data ruang kerja baru tidak valid.')
      return
    }
    createMutation.mutate(
      { body: parsed.data, idempotencyKey: crypto.randomUUID() },
      {
        onSuccess: () => {
          setName('')
          setSlug('')
        },
        onError: (error) => {
          onError(errorMessage(error, 'Gagal membuat ruang kerja baru.'))
        },
      },
    )
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Buat ruang kerja baru</CardTitle>
        <CardDescription>
          Ruang kerja baru menggunakan mata uang IDR dan mengisolasi seluruh data cabang.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2">
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="workspace-create-name">Nama ruang kerja</Label>
            <Input
              id="workspace-create-name"
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="Toko Nusantara"
              disabled={createMutation.isPending}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="workspace-create-slug">Pengenal URL</Label>
            <Input
              id="workspace-create-slug"
              value={slug}
              onChange={(event) => setSlug(event.target.value)}
              placeholder="toko-nusantara"
              autoComplete="off"
              disabled={createMutation.isPending}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="workspace-create-timezone">Zona waktu</Label>
            <Input
              id="workspace-create-timezone"
              value={timezone}
              onChange={(event) => setTimezone(event.target.value)}
              disabled={createMutation.isPending}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="workspace-create-currency">Mata uang</Label>
            <Input id="workspace-create-currency" value="IDR" disabled />
          </div>
          <div className="sm:col-span-2">
            <Button type="submit" disabled={createMutation.isPending}>
              {createMutation.isPending ? 'Membuat…' : 'Buat ruang kerja'}
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}

function MembersAndOwnershipCard({
  workspace,
  isOwner,
  enabled,
  onError,
}: {
  workspace: WorkspaceDetail
  isOwner: boolean
  enabled: boolean
  onError: (message: string | null) => void
}) {
  const membersQuery = useWorkspaceMembers(enabled)
  const transferMutation = useTransferOwnership()
  const archiveMutation = useArchiveCurrentWorkspace()
  const [targetUserId, setTargetUserId] = useState('')

  function handleTransfer(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    onError(null)
    const parsedId = workspaceIdSchema.safeParse(targetUserId.trim())
    if (!parsedId.success) {
      onError('Masukkan ID pengguna pemilik baru dalam format UUID yang valid.')
      return
    }
    transferMutation.mutate(
      {
        body: { new_owner_user_id: parsedId.data, expected_version: workspace.version },
        idempotencyKey: crypto.randomUUID(),
      },
      {
        onSuccess: () => setTargetUserId(''),
        onError: (error) => {
          onError(errorMessage(error, 'Gagal memindahkan kepemilikan ruang kerja.'))
        },
      },
    )
  }

  function handleArchive() {
    onError(null)
    archiveMutation.mutate(
      { body: { expected_version: workspace.version }, idempotencyKey: crypto.randomUUID() },
      {
        onError: (error) => {
          onError(errorMessage(error, 'Gagal mengarsipkan ruang kerja.'))
        },
      },
    )
  }

  return (
    <div className="flex flex-col gap-6">
      <Card>
        <CardHeader>
          <CardTitle>Anggota ruang kerja</CardTitle>
          <CardDescription>Daftar akun yang memiliki akses ke ruang kerja aktif.</CardDescription>
        </CardHeader>
        <CardContent>
          {membersQuery.isLoading ? (
            <p role="status" className="text-sm text-muted-foreground">
              Memuat daftar anggota…
            </p>
          ) : membersQuery.error ? (
            <Alert variant="destructive">
              <AlertTitle>Gagal memuat daftar anggota</AlertTitle>
              <AlertDescription className="flex flex-wrap items-center justify-between gap-2">
                <span>
                  {errorMessage(membersQuery.error, 'Daftar anggota belum dapat dimuat.')}
                </span>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => membersQuery.refetch()}
                >
                  Coba lagi
                </Button>
              </AlertDescription>
            </Alert>
          ) : !membersQuery.data || membersQuery.data.items.length === 0 ? (
            <p className="text-sm text-muted-foreground">Belum ada anggota lain.</p>
          ) : (
            <ul className="flex flex-col gap-2">
              {membersQuery.data.items.map((member) => (
                <li
                  key={member.id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-lg border p-3"
                >
                  <div className="flex flex-col gap-0.5">
                    <span className="font-medium">{member.email}</span>
                    <span className="font-mono text-xs text-muted-foreground">
                      {member.user_id}
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge variant="secondary">{member.role}</Badge>
                    <Badge variant="outline">{member.status}</Badge>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      {isOwner ? (
        <Card>
          <CardHeader>
            <CardTitle>Transfer kepemilikan dan arsip</CardTitle>
            <CardDescription>
              Tindakan ini hanya tersedia untuk pemilik ruang kerja aktif.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-6">
            <form
              onSubmit={handleTransfer}
              className="flex flex-col gap-3 sm:flex-row sm:items-end"
            >
              <div className="flex flex-1 flex-col gap-1.5">
                <Label htmlFor="ownership-transfer-user-id">ID pengguna pemilik baru</Label>
                <Input
                  id="ownership-transfer-user-id"
                  value={targetUserId}
                  onChange={(event) => setTargetUserId(event.target.value)}
                  placeholder="UUID anggota aktif"
                  disabled={transferMutation.isPending}
                />
              </div>
              <Button type="submit" variant="outline" disabled={transferMutation.isPending}>
                {transferMutation.isPending ? 'Memindahkan…' : 'Transfer kepemilikan'}
              </Button>
            </form>

            <div className="flex flex-wrap items-center justify-between gap-3 border-t pt-4">
              <p className="text-sm text-muted-foreground">
                Mengarsipkan ruang kerja mencabut semua sesi aktif yang terhubung.
              </p>
              <AlertDialog>
                <AlertDialogTrigger asChild>
                  <Button type="button" variant="destructive" disabled={archiveMutation.isPending}>
                    Arsipkan ruang kerja
                  </Button>
                </AlertDialogTrigger>
                <AlertDialogContent>
                  <AlertDialogHeader>
                    <AlertDialogTitle>Arsipkan ruang kerja ini?</AlertDialogTitle>
                    <AlertDialogDescription>
                      Ruang kerja {workspace.name} akan diarsipkan dan seluruh sesi aktif dicabut.
                    </AlertDialogDescription>
                  </AlertDialogHeader>
                  <AlertDialogFooter>
                    <AlertDialogCancel>Batal</AlertDialogCancel>
                    <AlertDialogAction variant="destructive" onClick={handleArchive}>
                      Ya, arsipkan
                    </AlertDialogAction>
                  </AlertDialogFooter>
                </AlertDialogContent>
              </AlertDialog>
            </div>
          </CardContent>
        </Card>
      ) : null}
    </div>
  )
}

export function WorkspacePage() {
  const workspaceQuery = useCurrentWorkspace()
  const [actionError, setActionError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState('overview')

  if (workspaceQuery.isLoading) {
    return (
      <main className="flex flex-1 flex-col items-center justify-center py-12">
        <Loader2 className="size-6 animate-spin text-primary" aria-hidden="true" />
        <p role="status">Memuat ruang kerja…</p>
      </main>
    )
  }

  if (workspaceQuery.error || !workspaceQuery.data) {
    return (
      <main className="flex-1 p-6">
        <div className="mx-auto max-w-4xl">
          <Alert variant="destructive">
            <AlertTitle>Gagal memuat ruang kerja</AlertTitle>
            <AlertDescription className="flex flex-wrap items-center justify-between gap-2">
              <span>
                {errorMessage(workspaceQuery.error, 'Tidak dapat memuat detail ruang kerja aktif.')}
              </span>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => workspaceQuery.refetch()}
              >
                Coba lagi
              </Button>
            </AlertDescription>
          </Alert>
        </div>
      </main>
    )
  }

  const workspace = workspaceQuery.data
  const canEdit = workspace.membership_role === 'owner' || workspace.membership_role === 'admin'
  const isOwner = workspace.membership_role === 'owner'

  return (
    <main className="flex-1 p-6">
      <div className="mx-auto flex max-w-4xl flex-col gap-6">
        <header className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex flex-col gap-2">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="type-page-heading">{workspace.name}</h1>
              <Badge>{workspace.status}</Badge>
              <Badge variant="secondary">{workspace.membership_role}</Badge>
              <Badge variant="outline">v{workspace.version}</Badge>
            </div>
            <p className="text-sm text-muted-foreground">
              <span className="font-mono">{workspace.slug}</span> · {workspace.currency} ·{' '}
              {workspace.timezone}
            </p>
          </div>
          <Button asChild variant="outline">
            <Link href="/workspaces/switch">
              <ArrowRightLeft aria-hidden="true" />
              Ganti ruang kerja
            </Link>
          </Button>
        </header>

        {actionError ? (
          <Alert variant="destructive">
            <AlertTitle>Permintaan tidak dapat diproses</AlertTitle>
            <AlertDescription>{actionError}</AlertDescription>
          </Alert>
        ) : null}

        <SelectWorkspaceCard onError={setActionError} />

        <Tabs
          value={activeTab}
          onValueChange={(value) => {
            setActionError(null)
            setActiveTab(value)
          }}
        >
          <TabsList>
            <TabsTrigger value="overview">Cabang & pengaturan</TabsTrigger>
            <TabsTrigger value="members">Anggota</TabsTrigger>
            <TabsTrigger value="create">Buat ruang kerja</TabsTrigger>
          </TabsList>
          <TabsContent value="overview" className="mt-4 flex flex-col gap-6">
            <BranchesCard
              branches={workspace.branches}
              canEdit={canEdit}
              onError={setActionError}
            />
            <ProfileSettingsCard
              key={`${workspace.id}-${workspace.version}`}
              workspace={workspace}
              canEdit={canEdit}
              onError={setActionError}
            />
          </TabsContent>
          <TabsContent value="members" className="mt-4">
            <MembersAndOwnershipCard
              workspace={workspace}
              isOwner={isOwner}
              enabled={activeTab === 'members'}
              onError={setActionError}
            />
          </TabsContent>
          <TabsContent value="create" className="mt-4">
            <CreateWorkspaceCard onError={setActionError} />
          </TabsContent>
        </Tabs>
      </div>
    </main>
  )
}
