# FG-21 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-ACT-001 · `POST /api/v1/action-center/requests`. Masukan untuk mengajukan perubahan harga beserta alasan mengikuti [alur](USER-FLOWS.md). Kembalikan status `proposed` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-ACT-001 · `action_center.proposed.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-ACT-001 | `POST /api/v1/action-center/requests` | EVT-ACT-001 | action_center.proposed.v1 | PROPOSED |
| API-ACT-002 | `POST /api/v1/actions/{action_id}/cancel` | EVT-ACT-002 | action.proposal_cancelled.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
