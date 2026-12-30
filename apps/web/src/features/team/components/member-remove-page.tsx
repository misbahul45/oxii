'use client'

import { AlertCircle, ArrowLeft, Loader2 } from 'lucide-react'
import Link from 'next/link'
import { useState } from 'react'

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
import { useCurrentWorkspace } from '@/features/workspace/hooks/use-workspace'

import { useRemoveTeamMember, useTeamMembers, useTeamPermissions } from '../hooks/use-team'
import { formatRoleLabel, formatTeamError } from '../lib/team-format'
import type { TeamMemberRemoveData } from '../schemas/team.schema'

export function MemberRemovePage({ initialMemberId = '' }: { initialMemberId?: string }) {
  const workspaceQuery = useCurrentWorkspace()
  const permissionsQuery = useTeamPermissions(Boolean(workspaceQuery.data))
  const callerRole = workspaceQuery.data?.membership_role ?? ''
  const effectivePermissions = new Set(permissionsQuery.data?.effective[callerRole] ?? [])
  const canManageMembers = effectivePermissions.has('team:manage_members')
  const membersQuery = useTeamMembers({ limit: 100, offset: 0 }, canManageMembers)
  const removeMutation = useRemoveTeamMember()

  const [selectedMemberId, setSelectedMemberId] = useState(initialMemberId)
  const [reassignToUserId, setReassignToUserId] = useState('')
  const [reason, setReason] = useState('')
  const [actionError, setActionError] = useState<string | null>(null)
  const [removedResult, setRemovedResult] = useState<TeamMemberRemoveData | null>(null)

  if (
    workspaceQuery.isLoading ||
    (Boolean(workspaceQuery.data) && permissionsQuery.isLoading) ||
    (canManageMembers && membersQuery.isLoading)
  ) {
    return (
      <main className="flex flex-1 flex-col items-center justify-center gap-2 py-12">
        <Loader2 className="size-5 animate-spin text-primary" aria-hidden="true" />
        <p role="status" className="text-sm text-muted-foreground">
          Loading member removal…
        </p>
      </main>
    )
  }

  if (workspaceQuery.error || !workspaceQuery.data) {
    return (
      <main className="flex-1 p-4 sm:p-6">
        <div className="mx-auto max-w-3xl">
          <Alert
            variant="destructive"
            className="border-red-700/35 bg-red-50/70 text-red-700 *:data-[slot=alert-description]:text-red-700 dark:border-destructive/40 dark:bg-destructive/10 dark:text-red-300 dark:*:data-[slot=alert-description]:text-red-300"
          >
            <AlertCircle aria-hidden="true" />
            <AlertTitle>Unable to load workspace context</AlertTitle>
            <AlertDescription className="flex flex-wrap items-center justify-between gap-2">
              <span>
                {formatTeamError(workspaceQuery.error, 'The active workspace could not be loaded.')}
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
        <div className="mx-auto max-w-3xl">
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
        </div>
      </main>
    )
  }

  if (!permissionsQuery.isLoading && !permissionsQuery.error && !canManageMembers) {
    return (
      <main className="flex-1 p-4 sm:p-6">
        <div className="mx-auto flex max-w-3xl flex-col gap-6">
          <header className="flex flex-wrap items-start justify-between gap-4">
            <div className="flex flex-col gap-1.5">
              <h1 className="type-page-heading">Remove member</h1>
              <p className="text-sm text-muted-foreground">
                Access revocation requires the Remove members permission.
              </p>
            </div>
            <Button asChild variant="outline" size="sm">
              <Link href="/team">
                <ArrowLeft aria-hidden="true" />
                Back to team
              </Link>
            </Button>
          </header>
          <Alert
            variant="destructive"
            className="border-red-700/35 bg-red-50/70 text-red-700 *:data-[slot=alert-description]:text-red-700 dark:border-destructive/40 dark:bg-destructive/10 dark:text-red-300 dark:*:data-[slot=alert-description]:text-red-300"
          >
            <AlertCircle aria-hidden="true" />
            <AlertTitle>Permission required</AlertTitle>
            <AlertDescription>
              You do not have permission to remove members from this workspace.
            </AlertDescription>
          </Alert>
        </div>
      </main>
    )
  }

  if (membersQuery.error || !membersQuery.data) {
    return (
      <main className="flex-1 p-4 sm:p-6">
        <div className="mx-auto max-w-3xl">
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
        </div>
      </main>
    )
  }

  const workspace = workspaceQuery.data
  const isOwner = callerRole === 'owner'
  const activeMembers = membersQuery.data.items.filter((member) => member.status === 'active')
  const activeOwnersCount = activeMembers.filter((member) => member.role === 'owner').length
  const selectedMember = activeMembers.find((member) => member.member_id === selectedMemberId)
  const isSelectedSoleOwner = selectedMember?.role === 'owner' && activeOwnersCount <= 1
  const isSelectedPrivilegedLocked =
    Boolean(selectedMember) &&
    !isOwner &&
    (selectedMember?.role === 'owner' || selectedMember?.role === 'admin')
  const requiresReassignment = (selectedMember?.active_jobs_count ?? 0) > 0
  const reassignmentCandidates = activeMembers.filter((member) => {
    if (member.user_id === selectedMember?.user_id) return false
    const rolePermissions =
      member.effective_permissions ?? permissionsQuery.data?.effective[member.role] ?? []
    return rolePermissions.includes('jobs:write')
  })
  const trimmedReason = reason.trim()

  function handleConfirmRemove() {
    if (!selectedMember) {
      setActionError('Select an active member to remove.')
      return
    }
    if (isSelectedSoleOwner) {
      setActionError('The sole active workspace owner cannot be removed. Transfer ownership first.')
      return
    }
    if (isSelectedPrivilegedLocked) {
      setActionError('Only workspace owners can remove admin or owner members.')
      return
    }
    if (requiresReassignment && !reassignToUserId) {
      setActionError('Choose another active teammate to receive active jobs before continuing.')
      return
    }
    setActionError(null)
    setRemovedResult(null)
    removeMutation.mutate(
      {
        memberId: selectedMember.member_id,
        body: {
          expected_version: workspace.version,
          reassign_to_user_id: requiresReassignment ? reassignToUserId : null,
          reason: trimmedReason.length > 0 ? trimmedReason : null,
        },
      },
      {
        onSuccess: (result) => {
          setRemovedResult(result)
          setSelectedMemberId('')
          setReassignToUserId('')
          setReason('')
          setActionError(null)
        },
        onError: (error) => {
          setActionError(formatTeamError(error, 'Unable to remove member.'))
        },
      },
    )
  }

  const canOpenConfirm =
    Boolean(selectedMember) &&
    !isSelectedSoleOwner &&
    !isSelectedPrivilegedLocked &&
    (!requiresReassignment || Boolean(reassignToUserId)) &&
    !removeMutation.isPending

  return (
    <main className="flex-1 p-4 sm:p-6">
      <div className="mx-auto flex max-w-3xl flex-col gap-6">
        <header className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex flex-col gap-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="type-page-heading">Remove member</h1>
              <Badge variant="outline" className="tabular-nums">
                v{workspace.version}
              </Badge>
            </div>
            <p className="text-sm text-muted-foreground">
              Revoke access from {workspace.name} immediately and reassign any active jobs at the
              same time.
            </p>
          </div>
          <Button asChild variant="outline">
            <Link href="/team">
              <ArrowLeft aria-hidden="true" />
              Back to team
            </Link>
          </Button>
        </header>

        <Card>
          <CardHeader>
            <CardTitle>Select active member</CardTitle>
            <CardDescription>
              The sole owner cannot be removed. If a member holds active jobs, choose an active
              teammate to take them over.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-5">
            {activeMembers.length === 0 ? (
              <p className="text-sm text-muted-foreground">No active members found.</p>
            ) : (
              <ul className="flex flex-col gap-2">
                {activeMembers.map((member) => {
                  const isSelected = member.member_id === selectedMemberId
                  const rowIsSoleOwner = member.role === 'owner' && activeOwnersCount <= 1
                  const rowIsPrivilegedLocked =
                    !isOwner && (member.role === 'owner' || member.role === 'admin')
                  return (
                    <li key={member.member_id}>
                      <button
                        type="button"
                        aria-pressed={isSelected}
                        onClick={() => {
                          setSelectedMemberId(member.member_id)
                          setReassignToUserId('')
                          setActionError(null)
                          setRemovedResult(null)
                        }}
                        className={`flex w-full flex-wrap items-center justify-between gap-2 rounded-lg border p-3 text-left transition-colors ${
                          isSelected ? 'border-primary bg-primary/5' : 'hover:bg-muted/50'
                        }`}
                      >
                        <div className="flex min-w-0 flex-col gap-0.5">
                          <span className="font-medium break-all">{member.email}</span>
                          <span className="font-mono text-xs break-all text-muted-foreground">
                            {member.user_id}
                          </span>
                        </div>
                        <div className="flex flex-wrap items-center gap-2">
                          <Badge variant="secondary">{formatRoleLabel(member.role)}</Badge>
                          {rowIsSoleOwner ? <Badge variant="outline">Sole owner</Badge> : null}
                          {!rowIsSoleOwner && rowIsPrivilegedLocked ? (
                            <Badge variant="outline">Owner only</Badge>
                          ) : null}
                          <Badge
                            variant={member.active_jobs_count > 0 ? 'destructive' : 'outline'}
                            className={
                              member.active_jobs_count > 0
                                ? 'text-red-700 tabular-nums dark:text-red-300'
                                : 'tabular-nums'
                            }
                          >
                            {member.active_jobs_count} active job
                            {member.active_jobs_count === 1 ? '' : 's'}
                          </Badge>
                        </div>
                      </button>
                    </li>
                  )
                })}
              </ul>
            )}

            {selectedMember &&
            !isSelectedSoleOwner &&
            !isSelectedPrivilegedLocked &&
            requiresReassignment ? (
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="remove-reassign-user">Reassign active jobs to</Label>
                {reassignmentCandidates.length === 0 ? (
                  <p className="text-xs text-muted-foreground">
                    No active teammates with jobs:write permission are available to receive active
                    jobs.
                  </p>
                ) : (
                  <Select
                    value={reassignToUserId}
                    onValueChange={(value) => {
                      setReassignToUserId(value)
                      setActionError(null)
                    }}
                    disabled={removeMutation.isPending}
                  >
                    <SelectTrigger
                      id="remove-reassign-user"
                      className="w-full data-[size=default]:h-9"
                    >
                      <SelectValue placeholder="Choose an active teammate" />
                    </SelectTrigger>
                    <SelectContent>
                      {reassignmentCandidates.map((candidate) => (
                        <SelectItem key={candidate.user_id} value={candidate.user_id}>
                          {candidate.email} ({formatRoleLabel(candidate.role)})
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                )}
              </div>
            ) : null}

            <div className="flex flex-col gap-1.5">
              <Label htmlFor="remove-reason">Removal reason (optional)</Label>
              <Input
                id="remove-reason"
                className="h-9"
                value={reason}
                onChange={(event) => setReason(event.target.value)}
                placeholder="Example: Role transition"
                maxLength={500}
                disabled={removeMutation.isPending}
              />
            </div>

            <div className="flex justify-end">
              <AlertDialog>
                <AlertDialogTrigger asChild>
                  <Button
                    type="button"
                    variant="destructive"
                    size="lg"
                    className="h-9 w-full text-red-700 hover:bg-red-700/15 disabled:border disabled:border-border disabled:bg-neutral-100 disabled:text-neutral-600 disabled:opacity-100 sm:w-auto sm:min-w-[10rem] dark:text-red-300 dark:hover:bg-red-400/25 dark:disabled:bg-neutral-800 dark:disabled:text-neutral-400"
                    disabled={!canOpenConfirm}
                  >
                    {removeMutation.isPending ? (
                      <>
                        <Loader2 className="animate-spin" aria-hidden="true" />
                        Removing…
                      </>
                    ) : (
                      'Remove member'
                    )}
                  </Button>
                </AlertDialogTrigger>
                <AlertDialogContent>
                  <AlertDialogHeader>
                    <AlertDialogTitle>Remove member from workspace?</AlertDialogTitle>
                    <AlertDialogDescription>
                      Access for {selectedMember?.email} and all of their active sessions in this
                      workspace will be revoked immediately.
                      {requiresReassignment
                        ? ` ${selectedMember?.active_jobs_count} active job${selectedMember?.active_jobs_count === 1 ? '' : 's'} will be reassigned immediately.`
                        : ''}
                    </AlertDialogDescription>
                  </AlertDialogHeader>
                  <AlertDialogFooter>
                    <AlertDialogCancel>Cancel</AlertDialogCancel>
                    <AlertDialogAction
                      variant="destructive"
                      className="text-red-700 hover:bg-red-700/15 dark:text-red-300 dark:hover:bg-red-400/25"
                      onClick={handleConfirmRemove}
                    >
                      Confirm removal
                    </AlertDialogAction>
                  </AlertDialogFooter>
                </AlertDialogContent>
              </AlertDialog>
            </div>
          </CardContent>
        </Card>

        <div className="min-h-[6rem]">
          {actionError ? (
            <Alert
              variant="destructive"
              className="border-red-700/35 bg-red-50/70 text-red-700 *:data-[slot=alert-description]:text-red-700 dark:border-destructive/40 dark:bg-destructive/10 dark:text-red-300 dark:*:data-[slot=alert-description]:text-red-300"
            >
              <AlertCircle aria-hidden="true" />
              <AlertTitle>Member removal canceled</AlertTitle>
              <AlertDescription>{actionError}</AlertDescription>
            </Alert>
          ) : removedResult ? (
            <Alert>
              <AlertTitle>Member removed</AlertTitle>
              <AlertDescription>
                Access revoked. Reassigned jobs: {removedResult.reassigned_jobs_count}, revoked
                sessions: {removedResult.revoked_sessions_count}, workspace version: v
                {removedResult.version}.
              </AlertDescription>
            </Alert>
          ) : isSelectedSoleOwner ? (
            <Alert
              variant="destructive"
              className="border-red-700/35 bg-red-50/70 text-red-700 *:data-[slot=alert-description]:text-red-700 dark:border-destructive/40 dark:bg-destructive/10 dark:text-red-300 dark:*:data-[slot=alert-description]:text-red-300"
            >
              <AlertCircle aria-hidden="true" />
              <AlertTitle>Sole owner cannot be removed</AlertTitle>
              <AlertDescription className="flex flex-wrap items-center gap-2">
                <span>Add another owner or transfer ownership before removing this account.</span>
                <Link href="/workspace" className="underline">
                  Transfer ownership in workspace settings
                </Link>
              </AlertDescription>
            </Alert>
          ) : isSelectedPrivilegedLocked ? (
            <Alert
              variant="destructive"
              className="border-red-700/35 bg-red-50/70 text-red-700 *:data-[slot=alert-description]:text-red-700 dark:border-destructive/40 dark:bg-destructive/10 dark:text-red-300 dark:*:data-[slot=alert-description]:text-red-300"
            >
              <AlertCircle aria-hidden="true" />
              <AlertTitle>Owner permission required</AlertTitle>
              <AlertDescription>
                Only workspace owners can remove admin or owner members.
              </AlertDescription>
            </Alert>
          ) : selectedMember && requiresReassignment ? (
            <Alert
              variant="destructive"
              className="border-red-700/35 bg-red-50/70 text-red-700 *:data-[slot=alert-description]:text-red-700 dark:border-destructive/40 dark:bg-destructive/10 dark:text-red-300 dark:*:data-[slot=alert-description]:text-red-300"
            >
              <AlertCircle aria-hidden="true" />
              <AlertTitle>Active jobs reassignment required</AlertTitle>
              <AlertDescription>
                {selectedMember.email} currently owns {selectedMember.active_jobs_count} active job
                {selectedMember.active_jobs_count === 1 ? '' : 's'}. Select another active member
                above to prevent orphaned work.
              </AlertDescription>
            </Alert>
          ) : null}
        </div>
      </div>
    </main>
  )
}
