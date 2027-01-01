import { OperationsPage } from '@/features/operations/operations-page'

export default async function Page({ params }: { params: Promise<{ order_id: string }> }) {
  return <OperationsPage operation="PUR-002" target={(await params).order_id} />
}
