# FG-16 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-FIN-001 · `POST /api/v1/finance/requests`. Masukan untuk membukukan pengeluaran Rp25000 mengikuti [alur](USER-FLOWS.md). Kembalikan status `posted` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-FIN-001 · `finance.posted.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-FIN-001 | `POST /api/v1/finance/requests` | EVT-FIN-001 | finance.posted.v1 | PROPOSED |
| API-FIN-002 | `POST /api/v1/finance/income` | EVT-FIN-002 | finance.income_recorded.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
