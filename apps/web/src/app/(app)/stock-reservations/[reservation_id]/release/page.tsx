import { OperationsPage } from '@/features/operations/operations-page'

export default async function Page({ params }: { params: Promise<{ reservation_id: string }> }) {
  return <OperationsPage operation="INV-002" target={(await params).reservation_id} />
}
