import type { WorkspaceDetail } from '@/features/workspace/schemas/workspace.schema'

const LIBRARY_ACCESS_ROLES: ReadonlySet<string> = new Set(['owner', 'editor', 'USER', 'user'])

export function canAccessWorkspaceLibrary(workspace: WorkspaceDetail | undefined): boolean {
  return (
    workspace !== undefined &&
    workspace.membership_status === 'active' &&
    LIBRARY_ACCESS_ROLES.has(workspace.membership_role)
  )
}
