# FG-37 · CONTRACTS

Usulan API-BIL-001 · `POST /api/v1/billing/requests`. Masukan untuk memeriksa konsumsi kuota bulanan mengikuti [alur](USER-FLOWS.md). Kembalikan status `calculated` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-BIL-001 · `billing.calculated.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-BIL-001 | `POST /api/v1/billing/requests` | EVT-BIL-001 | billing.calculated.v1 | PROPOSED |
| API-BIL-002 | `POST /api/v1/billing/limits` | EVT-BIL-002 | billing.quota_limit_reached.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
