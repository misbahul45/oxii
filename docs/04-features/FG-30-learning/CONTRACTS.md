# FG-30 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-LRN-001 · `POST /api/v1/learning/requests`. Masukan untuk mencatat hipotesis dari evaluasi mengikuti [alur](USER-FLOWS.md). Kembalikan status `proposed` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-LRN-001 · `learning.proposed.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-LRN-001 | `POST /api/v1/learning/requests` | EVT-LRN-001 | learning.proposed.v1 | PROPOSED |
| API-LRN-002 | `POST /api/v1/learning/hypotheses/{hypothesis_id}/review` | EVT-LRN-002 | learning.hypothesis_reviewed.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
