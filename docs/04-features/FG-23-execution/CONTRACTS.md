# FG-23 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-EXE-001 · `POST /api/v1/execution/requests`. Masukan untuk menjalankan usulan yang disetujui mengikuti [alur](USER-FLOWS.md). Kembalikan status `completed` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-EXE-001 · `execution.completed.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-EXE-001 | `POST /api/v1/execution/requests` | EVT-EXE-001 | execution.completed.v1 | PROPOSED |
| API-EXE-002 | `POST /api/v1/executions/{execution_id}/retry` | EVT-EXE-002 | execution.retry_requested.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
