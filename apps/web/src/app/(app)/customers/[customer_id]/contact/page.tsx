import { OperationsPage } from '@/features/operations/operations-page'

export default async function Page({ params }: { params: Promise<{ customer_id: string }> }) {
  return <OperationsPage operation="CUS-002" target={(await params).customer_id} />
}
