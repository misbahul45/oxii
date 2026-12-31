# FG-19 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-SIM-001 · `POST /api/v1/sandbox/requests`. Masukan untuk menguji kenaikan harga sepuluh persen mengikuti [alur](USER-FLOWS.md). Kembalikan status `simulated` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-SIM-001 · `sandbox.simulated.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-SIM-001 | `POST /api/v1/sandbox/requests` | EVT-SIM-001 | sandbox.simulated.v1 | PROPOSED |
| API-SIM-002 | `POST /api/v1/sandbox/scenarios/compare` | EVT-SIM-002 | sandbox.scenarios_compared.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
