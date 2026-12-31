import { redirect } from 'next/navigation'
import { ChatWorkspace } from '@/features/copilot/components/chat-workspace'
import type { HistoryData } from '@/features/copilot/run'
import { BackendError, backendFetch } from '@/lib/api/backend'
import { getSession } from '@/lib/auth/session'

export default async function CopilotRoute() {
  const session = await getSession()
  if (!session) redirect('/login?next=%2Fcopilot')
  let data: HistoryData
  try {
    const result = await backendFetch<HistoryData>('/api/v1/copilot/runs', {
      backendToken: session.token,
    })
    data = result.data
  } catch (error) {
    if (error instanceof BackendError && error.status === 401) redirect('/login?next=%2Fcopilot')
    return (
      <main>
        <h1 className="type-page-heading">Copilot</h1>
        <p className="my-4">
          {error instanceof BackendError && error.status === 403
            ? 'Hanya pemilik usaha yang dapat membuka percakapan.'
            : 'Riwayat belum dapat dimuat.'}
        </p>
        <a href="/copilot" className="underline">
          Coba lagi
        </a>
      </main>
    )
  }
  return <ChatWorkspace key={session.tenant_id + session.sub} initial={data} />
}
