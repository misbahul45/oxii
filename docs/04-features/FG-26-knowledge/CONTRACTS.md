# FG-26 · CONTRACTS

Usulan API-KNO-001 · `POST /api/v1/knowledge/requests`. Masukan untuk menerbitkan revisi panduan retur mengikuti [alur](USER-FLOWS.md). Kembalikan status `published` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-KNO-001 · `knowledge.published.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-KNO-001 | `POST /api/v1/knowledge/requests` | EVT-KNO-001 | knowledge.published.v1 | PROPOSED |
| API-KNO-002 | `POST /api/v1/knowledge/documents/{document_id}/archive` | EVT-KNO-002 | knowledge.version_archived.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
