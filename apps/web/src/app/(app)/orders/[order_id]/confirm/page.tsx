import { OperationsPage } from '@/features/operations/operations-page'
export default async function Page({ params }: { params: Promise<{ order_id: string }> }) {
  return <OperationsPage operation="SET-CONFIRM" target={(await params).order_id} />
}
