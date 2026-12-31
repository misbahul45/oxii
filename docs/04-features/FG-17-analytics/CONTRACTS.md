# FG-17 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-ANA-001 · `POST /api/v1/analytics/requests`. Masukan untuk menghitung omzet pesanan terpenuhi per hari mengikuti [alur](USER-FLOWS.md). Kembalikan status `computed` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-ANA-001 · `analytics.computed.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-ANA-001 | `POST /api/v1/analytics/requests` | EVT-ANA-001 | analytics.computed.v1 | PROPOSED |
| API-ANA-002 | `POST /api/v1/analytics/period-comparison` | EVT-ANA-002 | analytics.periods_compared.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
