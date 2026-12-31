# FG-25 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

Usulan API-MED-001 · `POST /api/v1/multimodal/requests`. Masukan untuk mengunggah foto nota mengikuti [alur](USER-FLOWS.md). Kembalikan status `previewed` dan request ID. Konflik versi menghasilkan 409, akses ditolak 403. EVT-MED-001 · `multimodal.previewed.v1` membawa ID korelasi dan versi tanpa isi sensitif.

## Kontrak yang direncanakan

| ID | Operasi usulan | Event ID | Event usulan | Status |
|---|---|---|---|
| API-MED-001 | `POST /api/v1/multimodal/requests` | EVT-MED-001 | multimodal.previewed.v1 | PROPOSED |
| API-MED-002 | `POST /api/v1/documents/{document_id}/corrections` | EVT-MED-002 | multimodal.extraction_corrected.v1 | PROPOSED |

Rute dan event berstatus usulan sampai schema/OpenAPI disepakati. Request/correlation ID berbeda dari `Idempotency-Key`.
