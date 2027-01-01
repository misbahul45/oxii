import { OperationsPage } from '@/features/operations/operations-page'

export default async function Page({ params }: { params: Promise<{ campaign_id: string }> }) {
  return <OperationsPage operation="CAM-002" target={(await params).campaign_id} />
}
