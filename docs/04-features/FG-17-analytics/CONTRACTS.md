# FG-17 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

API-ANA-001 · `POST /api/v1/analytics/requests`. Masukan untuk menghitung omzet pesanan terpenuhi per hari mengikuti [alur](USER-FLOWS.md). Kembalikan status `computed` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-ANA-001 · `analytics.computed.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak dalam peninjauan

| ID | Operasi | Event ID | Event | Status |
|---|---|---|---|
| API-ANA-001 | `POST /api/v1/analytics/requests` | EVT-ANA-001 | analytics.computed.v1 | IN_REVIEW |
| API-ANA-002 | `POST /api/v1/analytics/period-comparison` | EVT-ANA-002 | analytics.periods_compared.v1 | IN_REVIEW |

Lihat [bukti implementasi dan batas pengujian](../../11-engineering-loop/D2-EVIDENCE.md). Request/correlation ID berbeda dari `Idempotency-Key`.
