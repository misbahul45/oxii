# FG-04 · CONTRACTS

Bisnis Saya. D1 menentukan bisnis dari sesi. WSP-001 dan WSP-002 hanya arsip.

- API-BIZ-001 · IN_REVIEW · POST /api/v1/business · EVT-BIZ-001 · business.verified.v1
- API-PRF-001 · IN_REVIEW · POST /api/v1/profile · EVT-PRF-001 · profile.verified.v1
- API-ISO-001 · IN_REVIEW · POST /api/v1/isolation · EVT-ISO-001 · isolation.verified.v1

## Arsip sebelum migrasi dan referensi ID

Usulan API-WSP-001 · `POST /api/v1/workspace/requests`. Masukan untuk memilih ruang kerja berdasarkan slug mengikuti [alur](USER-FLOWS.md). Kembalikan status `active` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-WSP-001 · `workspace.active.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-WSP-001 | `POST /api/v1/workspace/requests` | EVT-WSP-001 | workspace.active.v1 | PROPOSED |
| API-WSP-002 | `POST /api/v1/workspaces/{workspace_id}/switch` | EVT-WSP-002 | workspace.switched.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
