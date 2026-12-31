# FG-39 · CONTRACTS

ADMIN mengelola platform dengan audit. Isi bisnis memerlukan akses dukungan terbatas.

Usulan API-ADM-001 · `POST /api/v1/administration/requests`. Masukan untuk meninjau permintaan akses dukungan terbatas mengikuti [alur](USER-FLOWS.md). Kembalikan status `reviewed` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-ADM-001 · `administration.reviewed.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-ADM-001 | `POST /api/v1/administration/requests` | EVT-ADM-001 | administration.reviewed.v1 | PROPOSED |
| API-ADM-002 | `POST /api/v1/admin/support-grants/{grant_id}/revoke` | EVT-ADM-002 | administration.support_access_revoked.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.

- API-ACC-001 · usulan POST /api/v1/accounts · EVT-ACC-001 · accounts.verified.v1

- API-ADJ-001 · usulan POST /api/v1/adjustments · EVT-ADJ-001 · adjustments.verified.v1
