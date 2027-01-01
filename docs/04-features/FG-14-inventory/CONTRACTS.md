# FG-14 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

API-INV-001 · `POST /api/v1/inventory/requests`. Masukan untuk mencadangkan satu unit stok terakhir mengikuti [alur](USER-FLOWS.md). Kembalikan status `reserved` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-INV-001 · `inventory.reserved.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak dalam peninjauan

| ID | Operasi | Event ID | Event | Status |
|---|---|---|---|
| API-INV-001 | `POST /api/v1/inventory/requests` | EVT-INV-001 | inventory.reserved.v1 | IN_REVIEW |
| API-INV-002 | `POST /api/v1/stock-reservations/{reservation_id}/release` | EVT-INV-002 | inventory.reservation_released.v1 | IN_REVIEW |
| API-INV-003 | `POST /api/v1/stock-transfers` | EVT-INV-003 | inventory.stock_transferred.v1 | IN_REVIEW |
| API-INV-004 | `POST /api/v1/stock-reconciliations` | EVT-INV-004 | inventory.stock_reconciled.v1 | IN_REVIEW |

Lihat [bukti implementasi dan batas pengujian](../../11-engineering-loop/D2-EVIDENCE.md). Request/correlation ID berbeda dari `Idempotency-Key`.
