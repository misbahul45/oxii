# FG-07 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-STR-001 · `POST /api/v1/strategy/requests`. Masukan untuk menentukan target margin dan tenggat mengikuti [alur](USER-FLOWS.md). Kembalikan status `planned` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-STR-001 · `strategy.planned.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-STR-001 | `POST /api/v1/strategy/requests` | EVT-STR-001 | strategy.planned.v1 | PROPOSED |
| API-STR-002 | `POST /api/v1/strategy/reviews` | EVT-STR-002 | strategy.progress_reviewed.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
