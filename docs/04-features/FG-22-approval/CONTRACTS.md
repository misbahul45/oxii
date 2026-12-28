# FG-22 · CONTRACTS

Usulan API-APR-001 · `POST /api/v1/approval/requests`. Masukan untuk menyetujui versi usulan yang ditampilkan mengikuti [alur](USER-FLOWS.md). Kembalikan status `approved` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-APR-001 · `approval.approved.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-APR-001 | `POST /api/v1/approval/requests` | EVT-APR-001 | approval.approved.v1 | PROPOSED |
| API-APR-002 | `POST /api/v1/approvals/{approval_id}/revision` | EVT-APR-002 | approval.revision_requested.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
