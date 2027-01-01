# FG-16 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

API-FIN-001 · `POST /api/v1/finance/requests`. Masukan untuk membukukan pengeluaran Rp25000 mengikuti [alur](USER-FLOWS.md). Kembalikan status `posted` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-FIN-001 · `finance.posted.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak dalam peninjauan

| ID | Operasi | Event ID | Event | Status |
|---|---|---|---|
| API-FIN-001 | `POST /api/v1/finance/requests` | EVT-FIN-001 | finance.posted.v1 | IN_REVIEW |
| API-FIN-002 | `POST /api/v1/finance/income` | EVT-FIN-002 | finance.income_recorded.v1 | IN_REVIEW |

Lihat [bukti implementasi dan batas pengujian](../../11-engineering-loop/D2-EVIDENCE.md). Request/correlation ID berbeda dari `Idempotency-Key`.
