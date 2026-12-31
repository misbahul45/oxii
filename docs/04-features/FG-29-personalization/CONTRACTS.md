# FG-29 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-PER-001 · `POST /api/v1/personalization/requests`. Masukan untuk memilih urutan kartu ringkasan mengikuti [alur](USER-FLOWS.md). Kembalikan status `customized` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-PER-001 · `personalization.customized.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-PER-001 | `POST /api/v1/personalization/requests` | EVT-PER-001 | personalization.customized.v1 | PROPOSED |
| API-PER-002 | `POST /api/v1/personalization/reset` | EVT-PER-002 | personalization.reset.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
