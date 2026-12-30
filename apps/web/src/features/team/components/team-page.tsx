'use client'

import { AlertCircle, Copy, Loader2, Trash2, UserMinus, X } from 'lucide-react'
import Link from 'next/link'
import { useState, type Dispatch, type FormEvent, type SetStateAction } from 'react'
import { toast } from 'sonner'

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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Switch } from '@/components/ui/switch'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { useCurrentWorkspace } from '@/features/workspace/hooks/use-workspace'

import {
  useInviteTeamMember,
  useRevokeTeamInvitation,
  useTeamActivity,
  useTeamInvitations,
  useTeamMembers,
  useTeamPermissions,
  useUpdateTeamMemberRole,
  useUpdateTeamPermission,
} from '../hooks/use-team'
import {
  TEAM_PERMISSION_INFO,
  formatActivityLabel,
  formatActivitySummary,
  formatInvitationStatusLabel,
  formatMemberStatusLabel,
  formatRoleLabel,
  formatTeamError,
  formatTeamTimestamp,
} from '../lib/team-format'
import {
  TEAM_ALL_PERMISSIONS,
  TEAM_INVITABLE_ROLES,
  teamInvitableRoleSchema,
  teamInviteBodySchema,
  type TeamInvitableRole,
  type TeamInvitationSummary,
  type TeamMemberSummary,
  type TeamPermission,
} from '../schemas/team.schema'

type IssuedInviteEntry = {
  id: string
  email: string
  role: string
  token: string
  expiresAt: string
}

function InviteMemberCard({
  callerRole,
  issuedInvites,
  setIssuedInvites,
  formError,
  setFormError,
  onError,
}: {
  callerRole: string
  issuedInvites: IssuedInviteEntry[]
  setIssuedInvites: Dispatch<SetStateAction<IssuedInviteEntry[]>>
  formError: string | null
  setFormError: Dispatch<SetStateAction<string | null>>
  onError: (message: string | null) => void
}) {
  const inviteMutation = useInviteTeamMember()
  const selectableRoles =
    callerRole === 'owner'
      ? TEAM_INVITABLE_ROLES
      : TEAM_INVITABLE_ROLES.filter((item) => item !== 'admin')
  const [email, setEmail] = useState('')
  const [role, setRole] = useState<TeamInvitableRole>('staff')
  const [expiresInHours, setExpiresInHours] = useState('72')
  const [errorField, setErrorField] = useState<'email' | 'hours' | null>(null)
  const [pendingNoTokenEmails, setPendingNoTokenEmails] = useState<string[]>([])

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError(null)
    setErrorField(null)
    onError(null)

    const trimmedHours = expiresInHours.trim()
    const hours = trimmedHours.length > 0 ? Number(trimmedHours) : Number.NaN
    const parsed = teamInviteBodySchema.safeParse({
      email,
      role,
      expires_in_hours: hours,
    })
    if (!parsed.success) {
      const firstIssue = parsed.error.issues[0]
      const issueField = firstIssue?.path[0]
      setErrorField(
        issueField === 'expires_in_hours' ? 'hours' : issueField === 'email' ? 'email' : null,
      )
      setFormError(firstIssue?.message ?? 'Invalid invitation details.')
      return
    }

    inviteMutation.mutate(
      { body: parsed.data },
      {
        onSuccess: (result) => {
          setEmail('')
          setFormError(null)
          setErrorField(null)
          onError(null)
          if (result.invite_token) {
            const entry: IssuedInviteEntry = {
              id: result.invitation.id,
              email: result.invitation.email,
              role: result.invitation.role,
              token: result.invite_token,
              expiresAt: result.invitation.expires_at,
            }
            setIssuedInvites((prev) => [entry, ...prev.filter((item) => item.id !== entry.id)])
          } else {
            setPendingNoTokenEmails((prev) =>
              prev.includes(result.invitation.email) ? prev : [result.invitation.email, ...prev],
            )
          }
        },
        onError: (error) => {
          setErrorField(null)
          setFormError(formatTeamError(error, 'Unable to create invitation.'))
        },
      },
    )
  }

  async function handleCopyText(value: string, label: string) {
    try {
      await navigator.clipboard.writeText(value)
      toast.success(`${label} copied to clipboard.`)
    } catch {
      toast.error(`Unable to copy ${label.toLowerCase()} automatically.`)
    }
  }

  function handleDismiss(id: string) {
    setIssuedInvites((prev) => prev.filter((item) => item.id !== id))
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Invite team member</CardTitle>
        <CardDescription>
          Issue a single-use invitation with a restricted role and an automatic expiration deadline.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <form
          onSubmit={handleSubmit}
          noValidate
          className="grid gap-4 sm:grid-cols-2 lg:grid-cols-[1fr_11rem_9rem_auto] lg:items-end"
        >
          <div className="flex flex-col gap-1.5 sm:col-span-2 lg:col-span-1">
            <Label htmlFor="team-invite-email" className="leading-5">
              Member email
            </Label>
            <Input
              id="team-invite-email"
              name="email"
              type="email"
              className="h-9"
              value={email}
              onChange={(event) => {
                setEmail(event.target.value)
                if (formError) {
                  setFormError(null)
                  setErrorField(null)
                }
              }}
              aria-invalid={Boolean(formError) && errorField === 'email'}
              aria-describedby={
                formError && errorField === 'email' ? 'team-invite-form-error' : undefined
              }
              placeholder="teammate@company.com"
              autoComplete="off"
              disabled={inviteMutation.isPending}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="team-invite-role" className="leading-5">
              Role
            </Label>
            <Select
              value={role}
              onValueChange={(value) => {
                const parsedRole = teamInvitableRoleSchema.safeParse(value)
                if (parsedRole.success) {
                  setRole(parsedRole.data)
                  if (formError) {
                    setFormError(null)
                    setErrorField(null)
                  }
                }
              }}
              disabled={inviteMutation.isPending}
            >
              <SelectTrigger id="team-invite-role" className="w-full data-[size=default]:h-9">
                <SelectValue placeholder="Select role" />
              </SelectTrigger>
              <SelectContent>
                {selectableRoles.map((item) => (
                  <SelectItem key={item} value={item}>
                    {formatRoleLabel(item)}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="team-invite-hours" className="leading-5">
              Expires in (hours)
            </Label>
            <Input
              id="team-invite-hours"
              name="expires_in_hours"
              type="number"
              className="h-9 tabular-nums"
              min={1}
              max={336}
              value={expiresInHours}
              aria-invalid={Boolean(formError) && errorField === 'hours'}
              aria-describedby={
                formError && errorField === 'hours' ? 'team-invite-form-error' : undefined
              }
              onChange={(event) => {
                setExpiresInHours(event.target.value)
                if (formError) {
                  setFormError(null)
                  setErrorField(null)
                }
              }}
              disabled={inviteMutation.isPending}
            />
          </div>
          <Button
            type="submit"
            size="lg"
            className="h-9 w-full sm:col-span-2 sm:w-auto sm:min-w-[10.5rem] sm:justify-self-end lg:col-span-1"
            disabled={inviteMutation.isPending}
          >
            {inviteMutation.isPending ? (
              <>
                <Loader2 className="animate-spin" aria-hidden="true" />
                Creating…
              </>
            ) : (
              'Create invitation'
            )}
          </Button>
        </form>

        {formError ? (
          <Alert
            id="team-invite-form-error"
            variant="destructive"
            className="border-red-700/35 bg-red-50/70 text-red-700 *:data-[slot=alert-description]:text-red-700 dark:border-destructive/40 dark:bg-destructive/10 dark:text-red-300 dark:*:data-[slot=alert-description]:text-red-300"
          >
            <AlertCircle aria-hidden="true" />
            <AlertTitle>Unable to create invitation</AlertTitle>
            <AlertDescription>{formError}</AlertDescription>
          </Alert>
        ) : null}

        {issuedInvites.length > 0 ? (
          <div
            role="region"
            aria-label="Issued one-time invitation links"
            className="flex flex-col gap-3 rounded-lg border bg-muted/30 p-4"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-col gap-0.5">
                <p className="text-sm font-medium">
                  One-time invitation tokens ({issuedInvites.length})
                </p>
                <p className="text-xs text-muted-foreground">
                  Stored in memory for this tab only for security. Refreshing clears them; revoke
                  and re-issue any lost invitation.
                </p>
              </div>
              {issuedInvites.length > 1 ? (
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => setIssuedInvites([])}
                >
                  <Trash2 aria-hidden="true" />
                  Clear all
                </Button>
              ) : null}
            </div>
            <ul className="flex flex-col gap-2.5">
              {issuedInvites.map((item) => {
                const inviteUrl =
                  typeof window !== 'undefined'
                    ? `${window.location.origin}/team/invitations#token=${encodeURIComponent(item.token)}`
                    : `/team/invitations#token=${encodeURIComponent(item.token)}`
                return (
                  <li
                    key={item.id}
                    className="flex flex-col gap-2 rounded-md border bg-background p-3"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-sm font-medium break-all">{item.email}</span>
                        <Badge variant="secondary">{formatRoleLabel(item.role)}</Badge>
                        <span className="text-xs text-muted-foreground">
                          Expires {formatTeamTimestamp(item.expiresAt)}
                        </span>
                      </div>
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon-sm"
                        aria-label={`Dismiss token for ${item.email}`}
                        onClick={() => handleDismiss(item.id)}
                      >
                        <X aria-hidden="true" />
                      </Button>
                    </div>
                    <code className="rounded bg-muted px-2 py-1.5 font-mono text-xs break-all">
                      {item.token}
                    </code>
                    <div className="flex flex-wrap items-center gap-2">
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() => handleCopyText(inviteUrl, 'Invite link')}
                      >
                        <Copy aria-hidden="true" />
                        Copy link
                      </Button>
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() => handleCopyText(item.token, 'Invite token')}
                      >
                        <Copy aria-hidden="true" />
                        Copy token
                      </Button>
                      <Button asChild variant="outline" size="sm">
                        <Link href="/team/invitations">Open invite page</Link>
                      </Button>
                    </div>
                  </li>
                )
              })}
            </ul>
          </div>
        ) : null}

        {pendingNoTokenEmails.length > 0 ? (
          <Alert>
            <AlertTitle>Invitation recorded as pending</AlertTitle>
            <AlertDescription>
              Saved for {pendingNoTokenEmails.join(', ')}. Automated email delivery is not enabled
              in this environment yet.
            </AlertDescription>
          </Alert>
        ) : null}
      </CardContent>
    </Card>
  )
}

function MemberRow({
  member,
  workspaceVersion,
  callerRole,
  canManageRoles,
  canManageMembers,
  onError,
}: {
  member: TeamMemberSummary
  workspaceVersion: number
  callerRole: string
  canManageRoles: boolean
  canManageMembers: boolean
  onError: (message: string | null) => void
}) {
  const roleMutation = useUpdateTeamMemberRole()
  const isOwner = callerRole === 'owner'
  const isPrivilegedTarget = member.role === 'owner' || member.role === 'admin'
  const canChangeRole =
    canManageRoles &&
    member.status === 'active' &&
    member.role !== 'owner' &&
    (isOwner || !isPrivilegedTarget)
  const canRemove =
    canManageMembers && member.status === 'active' && (isOwner || !isPrivilegedTarget)
  const selectableRoles = isOwner
    ? TEAM_INVITABLE_ROLES
    : TEAM_INVITABLE_ROLES.filter((item) => item !== 'admin')

  function handleRoleChange(nextValue: string) {
    const parsedRole = teamInvitableRoleSchema.safeParse(nextValue)
    if (!parsedRole.success || parsedRole.data === member.role) return
    onError(null)
    roleMutation.mutate(
      {
        memberId: member.member_id,
        body: {
          role: parsedRole.data,
          expected_version: workspaceVersion,
        },
      },
      {
        onError: (error) => {
          onError(formatTeamError(error, 'Unable to update member role.'))
        },
      },
    )
  }

  return (
    <TableRow>
      <TableCell>
        <div className="flex flex-col gap-0.5">
          <span className="font-medium">{member.email}</span>
          <span className="font-mono text-xs text-muted-foreground">{member.user_id}</span>
        </div>
      </TableCell>
      <TableCell>
        {canChangeRole ? (
          <Select
            value={member.role}
            onValueChange={handleRoleChange}
            disabled={roleMutation.isPending}
          >
            <SelectTrigger
              aria-label={`Change role for ${member.email}`}
              size="sm"
              className="w-36"
            >
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {selectableRoles.map((item) => (
                <SelectItem key={item} value={item}>
                  {formatRoleLabel(item)}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        ) : (
          <Badge variant="secondary">{formatRoleLabel(member.role)}</Badge>
        )}
      </TableCell>
      <TableCell>
        <Badge variant={member.status === 'active' ? 'default' : 'outline'}>
          {formatMemberStatusLabel(member.status)}
        </Badge>
      </TableCell>
      <TableCell className="tabular-nums">{member.active_jobs_count}</TableCell>
      <TableCell className="text-right">
        {canRemove ? (
          <Button asChild variant="outline" size="sm">
            <Link href={`/team/members/remove?memberId=${encodeURIComponent(member.member_id)}`}>
              Remove
            </Link>
          </Button>
        ) : (
          <span
            className="text-xs text-muted-foreground"
            title="Only workspace owners can manage this member"
          >
            Locked
          </span>
        )}
      </TableCell>
    </TableRow>
  )
}

function MobileMemberCard({
  member,
  workspaceVersion,
  callerRole,
  canManageRoles,
  canManageMembers,
  onError,
}: {
  member: TeamMemberSummary
  workspaceVersion: number
  callerRole: string
  canManageRoles: boolean
  canManageMembers: boolean
  onError: (message: string | null) => void
}) {
  const roleMutation = useUpdateTeamMemberRole()
  const isOwner = callerRole === 'owner'
  const isPrivilegedTarget = member.role === 'owner' || member.role === 'admin'
  const canChangeRole =
    canManageRoles &&
    member.status === 'active' &&
    member.role !== 'owner' &&
    (isOwner || !isPrivilegedTarget)
  const canRemove =
    canManageMembers && member.status === 'active' && (isOwner || !isPrivilegedTarget)
  const selectableRoles = isOwner
    ? TEAM_INVITABLE_ROLES
    : TEAM_INVITABLE_ROLES.filter((item) => item !== 'admin')

  function handleRoleChange(nextValue: string) {
    const parsedRole = teamInvitableRoleSchema.safeParse(nextValue)
    if (!parsedRole.success || parsedRole.data === member.role) return
    onError(null)
    roleMutation.mutate(
      {
        memberId: member.member_id,
        body: {
          role: parsedRole.data,
          expected_version: workspaceVersion,
        },
      },
      {
        onError: (error) => {
          onError(formatTeamError(error, 'Unable to update member role.'))
        },
      },
    )
  }

  return (
    <li className="flex flex-col gap-2.5 rounded-lg border p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-sm font-medium break-all">{member.email}</span>
        <Badge variant={member.status === 'active' ? 'default' : 'outline'}>
          {formatMemberStatusLabel(member.status)}
        </Badge>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          {canChangeRole ? (
            <Select
              value={member.role}
              onValueChange={handleRoleChange}
              disabled={roleMutation.isPending}
            >
              <SelectTrigger
                aria-label={`Change role for ${member.email}`}
                size="sm"
                className="w-32"
              >
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {selectableRoles.map((item) => (
                  <SelectItem key={item} value={item}>
                    {formatRoleLabel(item)}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          ) : (
            <Badge variant="secondary">{formatRoleLabel(member.role)}</Badge>
          )}
          <span className="text-xs text-muted-foreground tabular-nums">
            {member.active_jobs_count} active job
            {member.active_jobs_count === 1 ? '' : 's'}
          </span>
        </div>
        {canRemove ? (
          <Button asChild variant="outline" size="sm">
            <Link href={`/team/members/remove?memberId=${encodeURIComponent(member.member_id)}`}>
              Remove
            </Link>
          </Button>
        ) : (
          <span
            className="text-xs text-muted-foreground"
            title="Only workspace owners can manage this member"
          >
            Locked
          </span>
        )}
      </div>
    </li>
  )
}

function MembersTab({
  enabled,
  workspaceVersion,
  callerRole,
  canManageRoles,
  canManageMembers,
  onError,
}: {
  enabled: boolean
  workspaceVersion: number
  callerRole: string
  canManageRoles: boolean
  canManageMembers: boolean
  onError: (message: string | null) => void
}) {
  const membersQuery = useTeamMembers({ limit: 50, offset: 0 }, enabled)

  return (
    <Card className="min-h-[26rem] min-w-0">
      <CardHeader>
        <CardTitle>Members</CardTitle>
        <CardDescription>
          Manage active member roles and check active job counts before revoking access.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {membersQuery.isLoading ? (
          <p role="status" className="text-sm text-muted-foreground">
            Loading members…
          </p>
        ) : membersQuery.error ? (
          <Alert
            variant="destructive"
            className="border-red-700/35 bg-red-50/70 text-red-700 *:data-[slot=alert-description]:text-red-700 dark:border-destructive/40 dark:bg-destructive/10 dark:text-red-300 dark:*:data-[slot=alert-description]:text-red-300"
          >
            <AlertCircle aria-hidden="true" />
            <AlertTitle>Unable to load members</AlertTitle>
            <AlertDescription className="flex flex-wrap items-center justify-between gap-2">
              <span>{formatTeamError(membersQuery.error, 'Members could not be loaded.')}</span>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => membersQuery.refetch()}
              >
                Try again
              </Button>
            </AlertDescription>
          </Alert>
        ) : !membersQuery.data || membersQuery.data.items.length === 0 ? (
          <p className="text-sm text-muted-foreground">No members found in this workspace.</p>
        ) : (
          <>
            <ul className="flex flex-col gap-2.5 md:hidden">
              {membersQuery.data.items.map((member) => (
                <MobileMemberCard
                  key={member.member_id}
                  member={member}
                  workspaceVersion={workspaceVersion}
                  callerRole={callerRole}
                  canManageRoles={canManageRoles}
                  canManageMembers={canManageMembers}
                  onError={onError}
                />
              ))}
            </ul>
            <div className="hidden md:block">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Member</TableHead>
                    <TableHead>Role</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Active jobs</TableHead>
                    <TableHead className="text-right">Action</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {membersQuery.data.items.map((member) => (
                    <MemberRow
                      key={member.member_id}
                      member={member}
                      workspaceVersion={workspaceVersion}
                      callerRole={callerRole}
                      canManageRoles={canManageRoles}
                      canManageMembers={canManageMembers}
                      onError={onError}
                    />
                  ))}
                </TableBody>
              </Table>
            </div>
          </>
        )}
      </CardContent>
    </Card>
  )
}

function InvitationRow({
  invitation,
  callerRole,
  onRevoked,
  onError,
}: {
  invitation: TeamInvitationSummary
  callerRole: string
  onRevoked: (invitationId: string) => void
  onError: (message: string | null) => void
}) {
  const revokeMutation = useRevokeTeamInvitation()
  const isPending = invitation.status === 'pending'
  const canRevoke =
    isPending &&
    (callerRole === 'owner' || (invitation.role !== 'admin' && invitation.role !== 'owner'))

  function handleRevoke() {
    onError(null)
    revokeMutation.mutate(
      {
        invitationId: invitation.id,
        body: { expected_version: invitation.version },
      },
      {
        onSuccess: () => {
          onRevoked(invitation.id)
        },
        onError: (error) => {
          onError(formatTeamError(error, 'Unable to revoke invitation.'))
        },
      },
    )
  }

  return (
    <TableRow>
      <TableCell>
        <div className="flex flex-col gap-0.5">
          <span className="font-medium">{invitation.email}</span>
          <span className="text-xs text-muted-foreground">
            Expires {formatTeamTimestamp(invitation.expires_at)}
          </span>
        </div>
      </TableCell>
      <TableCell>
        <Badge variant="secondary">{formatRoleLabel(invitation.role)}</Badge>
      </TableCell>
      <TableCell>
        <Badge variant={isPending ? 'default' : 'outline'}>
          {formatInvitationStatusLabel(invitation.status)}
        </Badge>
      </TableCell>
      <TableCell className="tabular-nums">v{invitation.version}</TableCell>
      <TableCell className="text-right">
        {canRevoke ? (
          <AlertDialog>
            <AlertDialogTrigger asChild>
              <Button type="button" variant="outline" size="sm" disabled={revokeMutation.isPending}>
                {revokeMutation.isPending ? 'Revoking…' : 'Revoke'}
              </Button>
            </AlertDialogTrigger>
            <AlertDialogContent>
              <AlertDialogHeader>
                <AlertDialogTitle>Revoke this invitation?</AlertDialogTitle>
                <AlertDialogDescription>
                  The pending invitation for {invitation.email} will be canceled immediately and can
                  no longer be used.
                </AlertDialogDescription>
              </AlertDialogHeader>
              <AlertDialogFooter>
                <AlertDialogCancel>Cancel</AlertDialogCancel>
                <AlertDialogAction
                  variant="destructive"
                  className="text-red-700 hover:bg-red-700/15 dark:text-red-300 dark:hover:bg-red-400/25"
                  onClick={handleRevoke}
                >
                  Revoke invitation
                </AlertDialogAction>
              </AlertDialogFooter>
            </AlertDialogContent>
          </AlertDialog>
        ) : (
          <span className="text-xs text-muted-foreground">
            {isPending ? 'Owner only' : 'Closed'}
          </span>
        )}
      </TableCell>
    </TableRow>
  )
}

function MobileInvitationCard({
  invitation,
  callerRole,
  onRevoked,
  onError,
}: {
  invitation: TeamInvitationSummary
  callerRole: string
  onRevoked: (invitationId: string) => void
  onError: (message: string | null) => void
}) {
  const revokeMutation = useRevokeTeamInvitation()
  const isPending = invitation.status === 'pending'
  const canRevoke =
    isPending &&
    (callerRole === 'owner' || (invitation.role !== 'admin' && invitation.role !== 'owner'))

  function handleRevoke() {
    onError(null)
    revokeMutation.mutate(
      {
        invitationId: invitation.id,
        body: { expected_version: invitation.version },
      },
      {
        onSuccess: () => {
          onRevoked(invitation.id)
        },
        onError: (error) => {
          onError(formatTeamError(error, 'Unable to revoke invitation.'))
        },
      },
    )
  }

  return (
    <li className="flex flex-col gap-2.5 rounded-lg border p-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="flex min-w-0 flex-col gap-0.5">
          <span className="text-sm font-medium break-all">{invitation.email}</span>
          <span className="text-xs text-muted-foreground">
            Expires {formatTeamTimestamp(invitation.expires_at)}
          </span>
        </div>
        <Badge variant={isPending ? 'default' : 'outline'}>
          {formatInvitationStatusLabel(invitation.status)}
        </Badge>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="secondary">{formatRoleLabel(invitation.role)}</Badge>
          <span className="text-xs text-muted-foreground tabular-nums">v{invitation.version}</span>
        </div>
        {canRevoke ? (
          <AlertDialog>
            <AlertDialogTrigger asChild>
              <Button type="button" variant="outline" size="sm" disabled={revokeMutation.isPending}>
                {revokeMutation.isPending ? 'Revoking…' : 'Revoke'}
              </Button>
            </AlertDialogTrigger>
            <AlertDialogContent>
              <AlertDialogHeader>
                <AlertDialogTitle>Revoke this invitation?</AlertDialogTitle>
                <AlertDialogDescription>
                  The pending invitation for {invitation.email} will be canceled immediately and can
                  no longer be used.
                </AlertDialogDescription>
              </AlertDialogHeader>
              <AlertDialogFooter>
                <AlertDialogCancel>Cancel</AlertDialogCancel>
                <AlertDialogAction
                  variant="destructive"
                  className="text-red-700 hover:bg-red-700/15 dark:text-red-300 dark:hover:bg-red-400/25"
                  onClick={handleRevoke}
                >
                  Revoke invitation
                </AlertDialogAction>
              </AlertDialogFooter>
            </AlertDialogContent>
          </AlertDialog>
        ) : (
          <span className="text-xs text-muted-foreground">
            {isPending ? 'Owner only' : 'Closed'}
          </span>
        )}
      </div>
    </li>
  )
}

function InvitationsTab({
  enabled,
  callerRole,
  onRevoked,
  onError,
}: {
  enabled: boolean
  callerRole: string
  onRevoked: (invitationId: string) => void
  onError: (message: string | null) => void
}) {
  const invitationsQuery = useTeamInvitations({ limit: 50, offset: 0 }, enabled)

  return (
    <Card className="min-h-[26rem] min-w-0">
      <CardHeader>
        <CardTitle>Invitation history</CardTitle>
        <CardDescription>
          Review active and completed invitations with version-safe revocation controls.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {invitationsQuery.isLoading ? (
          <p role="status" className="text-sm text-muted-foreground">
            Loading invitations…
          </p>
        ) : invitationsQuery.error ? (
          <Alert
            variant="destructive"
            className="border-red-700/35 bg-red-50/70 text-red-700 *:data-[slot=alert-description]:text-red-700 dark:border-destructive/40 dark:bg-destructive/10 dark:text-red-300 dark:*:data-[slot=alert-description]:text-red-300"
          >
            <AlertCircle aria-hidden="true" />
            <AlertTitle>Unable to load invitations</AlertTitle>
            <AlertDescription className="flex flex-wrap items-center justify-between gap-2">
              <span>
                {formatTeamError(invitationsQuery.error, 'Invitations could not be loaded.')}
              </span>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => invitationsQuery.refetch()}
              >
                Try again
              </Button>
            </AlertDescription>
          </Alert>
        ) : !invitationsQuery.data || invitationsQuery.data.items.length === 0 ? (
          <p className="text-sm text-muted-foreground">No invitations recorded yet.</p>
        ) : (
          <>
            <ul className="flex flex-col gap-2.5 md:hidden">
              {invitationsQuery.data.items.map((invitation) => (
                <MobileInvitationCard
                  key={invitation.id}
                  invitation={invitation}
                  callerRole={callerRole}
                  onRevoked={onRevoked}
                  onError={onError}
                />
              ))}
            </ul>
            <div className="hidden md:block">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Email</TableHead>
                    <TableHead>Role</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Version</TableHead>
                    <TableHead className="text-right">Action</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {invitationsQuery.data.items.map((invitation) => (
                    <InvitationRow
                      key={invitation.id}
                      invitation={invitation}
                      callerRole={callerRole}
                      onRevoked={onRevoked}
                      onError={onError}
                    />
                  ))}
                </TableBody>
              </Table>
            </div>
          </>
        )}
      </CardContent>
    </Card>
  )
}

function PermissionsTab({
  enabled,
  isOwner,
  onError,
}: {
  enabled: boolean
  isOwner: boolean
  onError: (message: string | null) => void
}) {
  const permissionsQuery = useTeamPermissions(enabled)
  const updatePermissionMutation = useUpdateTeamPermission()
  const [selectedRole, setSelectedRole] = useState<TeamInvitableRole>('manager')

  function handleToggle(permission: TeamPermission, granted: boolean) {
    onError(null)
    updatePermissionMutation.mutate(
      { body: { role: selectedRole, permission, granted } },
      {
        onError: (error) => {
          onError(formatTeamError(error, 'Unable to update role permission override.'))
        },
      },
    )
  }

  const effectiveSet = new Set(permissionsQuery.data?.effective[selectedRole] ?? [])
  const defaultSet = new Set(permissionsQuery.data?.defaults[selectedRole] ?? [])
  const overrideMap = new Map<string, boolean>()
  for (const item of permissionsQuery.data?.overrides ?? []) {
    if (item.role === selectedRole) {
      overrideMap.set(item.permission, item.granted)
    }
  }

  return (
    <Card className="min-h-[26rem] min-w-0">
      <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex flex-col gap-1.5">
          <CardTitle>Role permissions</CardTitle>
          <CardDescription>
            {isOwner
              ? 'Customize workspace-level permission overrides for non-owner roles.'
              : 'Only workspace owners can modify role permission overrides.'}
          </CardDescription>
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="permission-role-select" className="text-xs text-muted-foreground">
            Role to inspect
          </Label>
          <Select
            value={selectedRole}
            onValueChange={(value) => {
              const parsedRole = teamInvitableRoleSchema.safeParse(value)
              if (parsedRole.success) setSelectedRole(parsedRole.data)
            }}
          >
            <SelectTrigger id="permission-role-select" className="w-40 data-[size=default]:h-9">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {TEAM_INVITABLE_ROLES.map((item) => (
                <SelectItem key={item} value={item}>
                  {formatRoleLabel(item)}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </CardHeader>
      <CardContent>
        {permissionsQuery.isLoading ? (
          <p role="status" className="text-sm text-muted-foreground">
            Loading permission matrix…
          </p>
        ) : permissionsQuery.error ? (
          <Alert
            variant="destructive"
            className="border-red-700/35 bg-red-50/70 text-red-700 *:data-[slot=alert-description]:text-red-700 dark:border-destructive/40 dark:bg-destructive/10 dark:text-red-300 dark:*:data-[slot=alert-description]:text-red-300"
          >
            <AlertCircle aria-hidden="true" />
            <AlertTitle>Unable to load permissions</AlertTitle>
            <AlertDescription className="flex flex-wrap items-center justify-between gap-2">
              <span>
                {formatTeamError(permissionsQuery.error, 'Permissions could not be loaded.')}
              </span>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => permissionsQuery.refetch()}
              >
                Try again
              </Button>
            </AlertDescription>
          </Alert>
        ) : (
          <ul className="flex flex-col gap-2">
            {TEAM_ALL_PERMISSIONS.map((permission) => {
              const info = TEAM_PERMISSION_INFO[permission]
              const isGranted = effectiveSet.has(permission)
              const isDefault = defaultSet.has(permission)
              const hasOverride = overrideMap.has(permission)
              const isOwnerLocked = permission === 'team:manage_permissions'
              return (
                <li
                  key={permission}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-lg border p-3"
                >
                  <div className="flex min-w-0 flex-col gap-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-medium">{info.label}</span>
                      {isOwnerLocked ? <Badge variant="secondary">Owner only</Badge> : null}
                      {hasOverride ? <Badge variant="secondary">Override</Badge> : null}
                      <Badge variant="outline">{isDefault ? 'Default on' : 'Default off'}</Badge>
                    </div>
                    <p className="text-xs text-muted-foreground">
                      <span>{info.description}</span>
                      <span className="mt-0.5 block font-mono text-[11px] text-muted-foreground sm:mt-0 sm:ml-1.5 sm:inline-block">
                        ({permission})
                      </span>
                    </p>
                  </div>
                  <div className="flex items-center gap-2.5">
                    <span className="w-auto text-left text-xs text-muted-foreground sm:w-16 sm:text-right">
                      {isGranted ? 'Allowed' : 'Denied'}
                    </span>
                    <Switch
                      aria-label={`${info.label} for ${formatRoleLabel(selectedRole)}`}
                      className="data-unchecked:border-neutral-400 data-unchecked:bg-neutral-200 dark:data-unchecked:border-transparent dark:data-unchecked:bg-input/80 data-disabled:opacity-80"
                      checked={isGranted}
                      disabled={!isOwner || isOwnerLocked || updatePermissionMutation.isPending}
                      onCheckedChange={(checked) => handleToggle(permission, checked)}
                    />
                  </div>
                </li>
              )
            })}
          </ul>
        )}
      </CardContent>
    </Card>
  )
}

function ActivityTab({ enabled }: { enabled: boolean }) {
  const activityQuery = useTeamActivity({ limit: 50, offset: 0 }, enabled)

  return (
    <Card className="min-h-[26rem] min-w-0">
      <CardHeader>
        <CardTitle>Governance activity</CardTitle>
        <CardDescription>
          Audit log of invitations, role updates, permission changes, and member removals.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {activityQuery.isLoading ? (
          <p role="status" className="text-sm text-muted-foreground">
            Loading team activity…
          </p>
        ) : activityQuery.error ? (
          <Alert
            variant="destructive"
            className="border-red-700/35 bg-red-50/70 text-red-700 *:data-[slot=alert-description]:text-red-700 dark:border-destructive/40 dark:bg-destructive/10 dark:text-red-300 dark:*:data-[slot=alert-description]:text-red-300"
          >
            <AlertCircle aria-hidden="true" />
            <AlertTitle>Unable to load team activity</AlertTitle>
            <AlertDescription className="flex flex-wrap items-center justify-between gap-2">
              <span>
                {formatTeamError(activityQuery.error, 'Team activity could not be loaded.')}
              </span>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => activityQuery.refetch()}
              >
                Try again
              </Button>
            </AlertDescription>
          </Alert>
        ) : !activityQuery.data || activityQuery.data.items.length === 0 ? (
          <p className="text-sm text-muted-foreground">No governance activity recorded yet.</p>
        ) : (
          <ol className="flex flex-col gap-3">
            {activityQuery.data.items.map((item) => {
              const badgeVariant =
                item.action === 'team.invitation_revoked.v1' ||
                item.action === 'team.member_removed.v1'
                  ? 'destructive'
                  : item.action === 'team.invitation_accepted.v1'
                    ? 'default'
                    : 'secondary'
              return (
                <li key={item.id} className="flex flex-col gap-2 rounded-lg border p-3.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge
                        variant={badgeVariant}
                        className={
                          badgeVariant === 'destructive'
                            ? 'text-red-700 dark:text-red-300'
                            : undefined
                        }
                      >
                        {formatActivityLabel(item.action)}
                      </Badge>
                    </div>
                    <span className="text-xs text-muted-foreground tabular-nums">
                      {formatTeamTimestamp(item.created_at)}
                    </span>
                  </div>
                  <p className="text-sm break-words">{formatActivitySummary(item)}</p>
                  {item.details ? (
                    <details className="text-xs text-muted-foreground">
                      <summary className="cursor-pointer select-none hover:text-foreground">
                        Technical details
                      </summary>
                      <pre className="mt-2 overflow-x-auto rounded bg-muted p-2 font-mono text-xs">
                        {JSON.stringify(item.details, null, 2)}
                      </pre>
                    </details>
                  ) : null}
                </li>
              )
            })}
          </ol>
        )}
      </CardContent>
    </Card>
  )
}

export function TeamPage() {
  const workspaceQuery = useCurrentWorkspace()
  const permissionsQuery = useTeamPermissions(Boolean(workspaceQuery.data))
  const [actionError, setActionError] = useState<string | null>(null)
  const [formError, setFormError] = useState<string | null>(null)
  const [issuedInvites, setIssuedInvites] = useState<IssuedInviteEntry[]>([])
  const [activeTab, setActiveTab] = useState('members')

  function handleInvitationRevoked(invitationId: string) {
    setIssuedInvites((prev) => prev.filter((item) => item.id !== invitationId))
  }

  if (workspaceQuery.isLoading || (Boolean(workspaceQuery.data) && permissionsQuery.isLoading)) {
    return (
      <main className="flex flex-1 flex-col items-center justify-center gap-2 py-12">
        <Loader2 className="size-5 animate-spin text-primary" aria-hidden="true" />
        <p role="status" className="text-sm text-muted-foreground">
          Loading team management…
        </p>
      </main>
    )
  }

  if (workspaceQuery.error || !workspaceQuery.data) {
    return (
      <main className="flex-1 p-4 sm:p-6">
        <div className="mx-auto max-w-6xl">
          <Alert
            variant="destructive"
            className="border-red-700/35 bg-red-50/70 text-red-700 *:data-[slot=alert-description]:text-red-700 dark:border-destructive/40 dark:bg-destructive/10 dark:text-red-300 dark:*:data-[slot=alert-description]:text-red-300"
          >
            <AlertCircle aria-hidden="true" />
            <AlertTitle>Unable to load workspace context</AlertTitle>
            <AlertDescription className="flex flex-wrap items-center justify-between gap-2">
              <span>
                {formatTeamError(
                  workspaceQuery.error,
                  'The active workspace could not be loaded for team management.',
                )}
              </span>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => workspaceQuery.refetch()}
              >
                Try again
              </Button>
            </AlertDescription>
          </Alert>
        </div>
      </main>
    )
  }

  if (permissionsQuery.error) {
    return (
      <main className="flex-1 p-4 sm:p-6">
        <div className="mx-auto max-w-6xl">
          <Alert
            variant="destructive"
            className="border-red-700/35 bg-red-50/70 text-red-700 *:data-[slot=alert-description]:text-red-700 dark:border-destructive/40 dark:bg-destructive/10 dark:text-red-300 dark:*:data-[slot=alert-description]:text-red-300"
          >
            <AlertCircle aria-hidden="true" />
            <AlertTitle>Unable to load permissions</AlertTitle>
            <AlertDescription className="flex flex-wrap items-center justify-between gap-2">
              <span>
                {formatTeamError(permissionsQuery.error, 'Role permissions could not be loaded.')}
              </span>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => permissionsQuery.refetch()}
              >
                Try again
              </Button>
            </AlertDescription>
          </Alert>
        </div>
      </main>
    )
  }

  const workspace = workspaceQuery.data
  const callerRole = workspace.membership_role
  const isOwner = callerRole === 'owner'
  const effectivePermissions = new Set(permissionsQuery.data?.effective[callerRole] ?? [])
  const canViewMembers = effectivePermissions.has('team:view_activity')
  const canInvite = effectivePermissions.has('team:invite')
  const canManageMembers = effectivePermissions.has('team:manage_members')
  const canManageRoles = effectivePermissions.has('team:manage_roles')

  const availableTabs: string[] = []
  if (canViewMembers) availableTabs.push('members')
  if (canInvite) availableTabs.push('invitations')
  availableTabs.push('permissions')
  if (canViewMembers) availableTabs.push('activity')
  const currentTab = availableTabs.includes(activeTab)
    ? activeTab
    : (availableTabs[0] ?? 'permissions')

  return (
    <main className="flex-1 p-4 sm:p-6">
      <div className="mx-auto flex max-w-6xl flex-col gap-6">
        <header className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex flex-col gap-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="type-page-heading">Team & Permissions</h1>
              <Badge variant="secondary">{formatRoleLabel(callerRole)}</Badge>
              <Badge variant="outline" className="tabular-nums">
                v{workspace.version}
              </Badge>
            </div>
            <p className="text-sm text-muted-foreground">
              Workspace <span className="font-medium text-foreground">{workspace.name}</span> (
              <span className="font-mono">{workspace.slug}</span>)
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button asChild variant="outline">
              <Link href="/team/invitations">Accept invitation</Link>
            </Button>
            {canManageMembers ? (
              <Button asChild variant="outline">
                <Link href="/team/members/remove">
                  <UserMinus aria-hidden="true" />
                  Remove member
                </Link>
              </Button>
            ) : null}
          </div>
        </header>

        {canInvite ? (
          <InviteMemberCard
            callerRole={callerRole}
            issuedInvites={issuedInvites}
            setIssuedInvites={setIssuedInvites}
            formError={formError}
            setFormError={setFormError}
            onError={setActionError}
          />
        ) : null}

        <Tabs
          value={currentTab}
          onValueChange={(value) => {
            setActionError(null)
            setFormError(null)
            setActiveTab(value)
          }}
        >
          <TabsList className="grid w-full max-w-full grid-cols-2 gap-1 group-data-horizontal/tabs:h-auto sm:inline-flex sm:w-fit sm:flex-wrap sm:justify-start sm:gap-0.5">
            {canViewMembers ? (
              <TabsTrigger
                value="members"
                className="h-7 px-2 text-xs transition-none after:hidden sm:px-3 sm:text-sm"
              >
                Members
              </TabsTrigger>
            ) : null}
            {canInvite ? (
              <TabsTrigger
                value="invitations"
                className="h-7 px-2 text-xs transition-none after:hidden sm:px-3 sm:text-sm"
              >
                Invitations
              </TabsTrigger>
            ) : null}
            <TabsTrigger
              value="permissions"
              className="h-7 px-2 text-xs transition-none after:hidden sm:px-3 sm:text-sm"
            >
              Role permissions
            </TabsTrigger>
            {canViewMembers ? (
              <TabsTrigger
                value="activity"
                className="h-7 px-2 text-xs transition-none after:hidden sm:px-3 sm:text-sm"
              >
                Activity
              </TabsTrigger>
            ) : null}
          </TabsList>
          {canViewMembers ? (
            <TabsContent value="members" className="mt-4">
              <MembersTab
                enabled={currentTab === 'members'}
                workspaceVersion={workspace.version}
                callerRole={callerRole}
                canManageRoles={canManageRoles}
                canManageMembers={canManageMembers}
                onError={setActionError}
              />
            </TabsContent>
          ) : null}
          {canInvite ? (
            <TabsContent value="invitations" className="mt-4">
              <InvitationsTab
                enabled={currentTab === 'invitations'}
                callerRole={callerRole}
                onRevoked={handleInvitationRevoked}
                onError={setActionError}
              />
            </TabsContent>
          ) : null}
          <TabsContent value="permissions" className="mt-4">
            <PermissionsTab
              enabled={currentTab === 'permissions'}
              isOwner={isOwner}
              onError={setActionError}
            />
          </TabsContent>
          {canViewMembers ? (
            <TabsContent value="activity" className="mt-4">
              <ActivityTab enabled={currentTab === 'activity'} />
            </TabsContent>
          ) : null}
        </Tabs>

        <div className="min-h-[4.5rem]">
          {actionError ? (
            <Alert
              variant="destructive"
              className="border-red-700/35 bg-red-50/70 text-red-700 *:data-[slot=alert-description]:text-red-700 dark:border-destructive/40 dark:bg-destructive/10 dark:text-red-300 dark:*:data-[slot=alert-description]:text-red-300"
            >
              <AlertCircle aria-hidden="true" />
              <AlertTitle>Action could not be completed</AlertTitle>
              <AlertDescription>{actionError}</AlertDescription>
            </Alert>
          ) : null}
        </div>
      </div>
    </main>
  )
}
