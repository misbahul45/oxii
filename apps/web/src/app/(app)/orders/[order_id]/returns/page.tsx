import { OperationsPage } from '@/features/operations/operations-page'

export default async function Page({ params }: { params: Promise<{ order_id: string }> }) {
  return <OperationsPage operation="SAL-004" target={(await params).order_id} />
}
