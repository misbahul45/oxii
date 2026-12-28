# Registri entitas

Tabel berikut adalah ringkasan kunci domain dan contoh lifecycle. Tabel ini bukan daftar lengkap mesin state. Cakupan seluruh 50 entitas §15 ada di [spesifikasi lifecycle](STATE-MACHINES.md). ID terdaftar ada di [state-machine registry](../registry/state-machines.json), sedangkan nama tabel dan status implementasi ada di [database table registry](../registry/database-tables.json).

| Entitas | Pemilik | Kunci domain penting | Lifecycle |
|---|---|---|---|
| User, Membership, Tenant | Identity and Workspace | user id, tenant id, role | aktif, undangan, dicabut |
| BusinessProfile | Onboarding | tenant id, timezone, currency | draft, confirmed |
| Product | Catalog | tenant id + SKU | draft, active, archived |
| Customer | Customer Relations | tenant id + customer code | active, archived |
| Order, OrderLine | Sales | tenant id, idempotency key, snapshot harga | draft, confirmed, fulfilled/cancelled |
| StockBalance, StockReservation, StockMovement | Inventory | tenant id, product id, location id | tersedia, ditahan, dilepas, dikonsumsi |
| PurchaseOrder, GoodsReceipt | Procurement | supplier reference, idempotency key | draft, ordered, received/cancelled |
| FinancialTransaction | Finance | tenant id, reference, amount, currency | draft, posted, reversed |
| MetricDefinition, MetricSnapshot | Analytics | definition version, time window | pending, computed, superseded |
| Document, DocumentVersion, EvidenceReference | Knowledge | tenant id, version, checksum | draft, published, revoked |
| AgentRun, AgentStep | Orchestration | tenant id, run id, correlation id | queued, running, waiting, terminal |
| ActionProposal, ApprovalDecision | Governance | proposal version, payload hash | proposed, approved/rejected/revised/expired |
| JobExecution, OutcomeRecord | Execution and Outcome | idempotency key, attempt, window | queued, running, succeeded/failed/unknown; outcome pending/evaluated |

Daftar ini mendeskripsikan domain. Nama tabel yang benar-benar ada tercatat terpisah di [cakupan tabel](../06-database/TABLE-COVERAGE.md).

[Daftar bagian](README.md)
