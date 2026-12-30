'use client'

import { AlertCircle, ArrowLeft, Loader2 } from 'lucide-react'
import Link from 'next/link'
import {
  useCallback,
  useEffect,
  useRef,
  useState,
  useSyncExternalStore,
  type FormEvent,
} from 'react'

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

import { useAcceptTeamInvitation, useRejectTeamInvitation } from '../hooks/use-team'
import { formatRoleLabel, formatTeamError } from '../lib/team-format'
import { teamTokenBodySchema, type TeamInvitationDecisionData } from '../schemas/team.schema'

function subscribeToNothing(): () => void {
  return () => {}
}

function extractTokenFromHash(hash: string): string {
  const cleaned = hash.startsWith('#') ? hash.slice(1) : hash
  if (!cleaned) return ''
  const params = new URLSearchParams(cleaned)
  return params.get('token')?.trim() ?? ''
}

export function InvitationRespondPage() {
  const acceptMutation = useAcceptTeamInvitation()
  const rejectMutation = useRejectTeamInvitation()
  const capturedHash = useRef<string | null>(null)
  const readHash = useCallback(() => {
    capturedHash.current ??= window.location.hash
    return capturedHash.current
  }, [])
  const initialHash = useSyncExternalStore(subscribeToNothing, readHash, () => '')
  const hashToken = extractTokenFromHash(initialHash)

  const [manualToken, setManualToken] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [decision, setDecision] = useState<TeamInvitationDecisionData | null>(null)

  const token = manualToken ?? hashToken

  useEffect(() => {
    if (window.location.hash) {
      window.history.replaceState(null, '', `${window.location.pathname}${window.location.search}`)
    }
  }, [])

  const isBusy = acceptMutation.isPending || rejectMutation.isPending

  function parseToken(): string | null {
    const parsed = teamTokenBodySchema.safeParse({ token })
    if (!parsed.success) {
      setDecision(null)
      setActionError(parsed.error.issues[0]?.message ?? 'Invalid invitation token.')
      return null
    }
    return parsed.data.token
  }

  function handleAccept() {
    const validatedToken = parseToken()
    if (!validatedToken) return
    acceptMutation.mutate(
      { body: { token: validatedToken } },
      {
        onSuccess: (result) => {
          capturedHash.current = ''
          setDecision(result)
          setManualToken('')
          setActionError(null)
        },
        onError: (error) => {
          setDecision(null)
          setActionError(formatTeamError(error, 'Unable to accept this invitation.'))
        },
      },
    )
  }

  function handleReject() {
    const validatedToken = parseToken()
    if (!validatedToken) return
    rejectMutation.mutate(
      { body: { token: validatedToken } },
      {
        onSuccess: (result) => {
          capturedHash.current = ''
          setDecision(result)
          setManualToken('')
          setActionError(null)
        },
        onError: (error) => {
          setDecision(null)
          setActionError(formatTeamError(error, 'Unable to decline this invitation.'))
        },
      },
    )
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    handleAccept()
  }

  return (
    <main className="flex-1 p-4 sm:p-6">
      <div className="mx-auto flex max-w-2xl flex-col gap-6">
        <header className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex flex-col gap-1.5">
            <h1 className="type-page-heading">Respond to team invitation</h1>
            <p className="text-sm text-muted-foreground">
              Paste your one-time invitation token to join or decline access to a workspace.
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
            <CardTitle>Enter invitation details</CardTitle>
            <CardDescription>
              Tokens can only be used once. Make sure your signed-in account matches the invited
              email and is verified before accepting.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="flex flex-col gap-4" noValidate>
              <div className="flex flex-col gap-1.5">
                <Label htmlFor="invite-response-token">One-time token</Label>
                <Input
                  id="invite-response-token"
                  name="token"
                  type="password"
                  className="h-9"
                  autoComplete="off"
                  value={token}
                  aria-invalid={Boolean(actionError)}
                  aria-describedby={actionError ? 'invite-response-error' : undefined}
                  onChange={(event) => {
                    setManualToken(event.target.value)
                    if (actionError) setActionError(null)
                  }}
                  placeholder="Paste your one-time invitation token"
                  disabled={isBusy}
                />
              </div>
              <div className="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
                <Button
                  type="button"
                  variant="outline"
                  size="lg"
                  className="h-9 w-full sm:w-auto sm:min-w-[10.5rem]"
                  disabled={isBusy}
                  onClick={handleReject}
                >
                  {rejectMutation.isPending ? (
                    <>
                      <Loader2 className="animate-spin" aria-hidden="true" />
                      Declining…
                    </>
                  ) : (
                    'Decline invitation'
                  )}
                </Button>
                <Button
                  type="submit"
                  size="lg"
                  className="h-9 w-full sm:w-auto sm:min-w-[10.5rem]"
                  disabled={isBusy}
                >
                  {acceptMutation.isPending ? (
                    <>
                      <Loader2 className="animate-spin" aria-hidden="true" />
                      Accepting…
                    </>
                  ) : (
                    'Accept invitation'
                  )}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>

        <div className="min-h-[5.5rem]">
          {actionError ? (
            <Alert
              id="invite-response-error"
              variant="destructive"
              className="border-red-700/35 bg-red-50/70 text-red-700 *:data-[slot=alert-description]:text-red-700 dark:border-destructive/40 dark:bg-destructive/10 dark:text-red-300 dark:*:data-[slot=alert-description]:text-red-300"
            >
              <AlertCircle aria-hidden="true" />
              <AlertTitle>Invitation could not be processed</AlertTitle>
              <AlertDescription>{actionError}</AlertDescription>
            </Alert>
          ) : decision ? (
            <Alert>
              <AlertTitle>
                {decision.status === 'accepted' ? 'Invitation accepted' : 'Invitation declined'}
              </AlertTitle>
              <AlertDescription className="flex flex-col gap-3">
                <span>
                  {decision.status === 'accepted'
                    ? `${decision.invitation.email} joined as ${formatRoleLabel(decision.invitation.role)}.`
                    : `The invitation for ${decision.invitation.email} has been declined.`}
                </span>
                <div className="flex flex-wrap gap-2">
                  {decision.status === 'accepted' ? (
                    <Button asChild size="sm">
                      <Link href="/workspaces/switch">Switch workspace</Link>
                    </Button>
                  ) : null}
                  <Button asChild variant="outline" size="sm">
                    <Link href="/team">Open team page</Link>
                  </Button>
                </div>
              </AlertDescription>
            </Alert>
          ) : null}
        </div>
      </div>
    </main>
  )
}
