# FG-18 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-TWN-001 · `POST /api/v1/digital-twin/requests`. Masukan untuk membekukan kondisi bisnis per tanggal mengikuti [alur](USER-FLOWS.md). Kembalikan status `frozen` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-TWN-001 · `digital_twin.frozen.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-TWN-001 | `POST /api/v1/digital-twin/requests` | EVT-TWN-001 | digital_twin.frozen.v1 | PROPOSED |
| API-TWN-002 | `POST /api/v1/digital-twin/snapshots/compare` | EVT-TWN-002 | digital_twin.snapshots_compared.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
