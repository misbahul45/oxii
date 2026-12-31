# FG-08 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-MKT-001 · `POST /api/v1/market-intelligence/requests`. Masukan untuk mencatat harga pesaing beserta sumber mengikuti [alur](USER-FLOWS.md). Kembalikan status `recorded` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-MKT-001 · `market_intelligence.recorded.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-MKT-001 | `POST /api/v1/market-intelligence/requests` | EVT-MKT-001 | market_intelligence.recorded.v1 | PROPOSED |
| API-MKT-002 | `POST /api/v1/market/compare` | EVT-MKT-002 | market.observations_compared.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
