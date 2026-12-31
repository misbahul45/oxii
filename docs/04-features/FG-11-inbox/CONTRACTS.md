# FG-11 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-INB-001 · `POST /api/v1/inbox/requests`. Masukan untuk menautkan percakapan ke pelanggan mengikuti [alur](USER-FLOWS.md). Kembalikan status `linked` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-INB-001 · `inbox.linked.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-INB-001 | `POST /api/v1/inbox/requests` | EVT-INB-001 | inbox.linked.v1 | PROPOSED |
| API-INB-002 | `POST /api/v1/leads/{lead_id}/assignment` | EVT-INB-002 | inbox.lead_assigned.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
