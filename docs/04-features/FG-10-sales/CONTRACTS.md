# FG-10 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-SAL-001 · `POST /api/v1/sales/requests`. Masukan untuk mengonfirmasi dua unit produk dalam pesanan mengikuti [alur](USER-FLOWS.md). Kembalikan status `confirmed` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-SAL-001 · `sales.confirmed.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-SAL-001 | `POST /api/v1/sales/requests` | EVT-SAL-001 | sales.confirmed.v1 | PROPOSED |
| API-SAL-002 | `POST /api/v1/orders/{order_id}/cancel` | EVT-SAL-002 | sales.order_cancelled.v1 | PROPOSED |
| API-SAL-003 | `POST /api/v1/orders/{order_id}/payments` | EVT-SAL-003 | sales.payment_recorded.v1 | PROPOSED |
| API-SAL-004 | `POST /api/v1/orders/{order_id}/returns` | EVT-SAL-004 | sales.return_refunded.v1 | PROPOSED |
| API-SAL-005 | `POST /api/v1/orders/{order_id}/fulfillment` | EVT-SAL-005 | sales.order_fulfilled.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
