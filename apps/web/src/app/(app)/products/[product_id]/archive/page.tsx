import { OperationsPage } from '@/features/operations/operations-page'

export default async function Page({ params }: { params: Promise<{ product_id: string }> }) {
  return <OperationsPage operation="PRD-002" target={(await params).product_id} />
}
