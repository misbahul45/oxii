# FG-13 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

API-PRD-001 · `POST /api/v1/catalog/requests`. Masukan untuk mendaftarkan SKU dan nama produk mengikuti [alur](USER-FLOWS.md). Kembalikan status `active` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-PRD-001 · `catalog.active.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak dalam peninjauan

| ID | Operasi | Event ID | Event | Status |
|---|---|---|---|
| API-PRD-001 | `POST /api/v1/catalog/requests` | EVT-PRD-001 | catalog.active.v1 | IN_REVIEW |
| API-PRD-002 | `POST /api/v1/products/{product_id}/archive` | EVT-PRD-002 | catalog.product_archived.v1 | IN_REVIEW |

Lihat [bukti implementasi dan batas pengujian](../../11-engineering-loop/D2-EVIDENCE.md). Request/correlation ID berbeda dari `Idempotency-Key`.
