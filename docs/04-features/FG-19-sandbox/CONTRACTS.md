# FG-19 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

API-SIM-001 · `POST /api/v1/sandbox/requests`. Masukan untuk menguji kenaikan harga sepuluh persen mengikuti [alur](USER-FLOWS.md). Kembalikan status `simulated` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-SIM-001 · `sandbox.simulated.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak dalam peninjauan

| ID | Operasi | Event ID | Event | Status |
|---|---|---|---|
| API-SIM-001 | `POST /api/v1/sandbox/requests` | EVT-SIM-001 | sandbox.simulated.v1 | IN_REVIEW |
| API-SIM-002 | `POST /api/v1/sandbox/scenarios/compare` | EVT-SIM-002 | sandbox.scenarios_compared.v1 | IN_REVIEW |

Lihat [bukti implementasi dan batas pengujian](../../11-engineering-loop/D2-EVIDENCE.md). Request/correlation ID berbeda dari `Idempotency-Key`.
