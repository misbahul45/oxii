# FG-15 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-PUR-001 · `POST /api/v1/procurement/requests`. Masukan untuk mencatat pesanan pembelian ke pemasok mengikuti [alur](USER-FLOWS.md). Kembalikan status `ordered` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-PUR-001 · `procurement.ordered.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-PUR-001 | `POST /api/v1/procurement/requests` | EVT-PUR-001 | procurement.ordered.v1 | PROPOSED |
| API-PUR-002 | `POST /api/v1/purchase-orders/{order_id}/receipts` | EVT-PUR-002 | procurement.goods_partially_received.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
