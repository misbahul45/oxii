# FG-28 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-MEM-001 · `POST /api/v1/memory/requests`. Masukan untuk mengonfirmasi preferensi dengan bukti mengikuti [alur](USER-FLOWS.md). Kembalikan status `confirmed` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-MEM-001 · `memory.confirmed.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-MEM-001 | `POST /api/v1/memory/requests` | EVT-MEM-001 | memory.confirmed.v1 | PROPOSED |
| API-MEM-002 | `POST /api/v1/memory/{memory_id}/revoke` | EVT-MEM-002 | memory.preference_revoked.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
